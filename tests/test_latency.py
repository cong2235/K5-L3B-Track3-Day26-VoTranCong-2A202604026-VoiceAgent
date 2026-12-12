"""Bonus C: đo latency từng lượt bằng observer và lệnh ``voice-agent latency``."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from voice_agent.cli import main
from voice_agent.config import load_config
from voice_agent.latency import (
    TurnLatencyTracker,
    expand_paths,
    make_latency_observer,
    percentile,
    summarize,
)
from voice_agent.transcript import TranscriptLogger, read_transcript


def make_tracker():
    records: list[dict] = []
    return TurnLatencyTracker(records.append), records


def test_latency_counts_from_real_end_of_speech():
    tracker, records = make_tracker()
    tracker.vad_stopped(at=10.0, stop_secs=0.2)  # người dùng thật sự ngừng nói lúc 9.8
    tracker.turn_stopped(at=10.5)
    tracker.bot_started(at=11.3)
    assert records == [
        {"latency_s": 1.5, "vad_wait_s": 0.2, "turn_wait_s": 0.5, "response_s": 0.8}
    ]


def test_greeting_and_duplicate_bot_frames_are_ignored():
    tracker, records = make_tracker()
    assert tracker.bot_started(at=1.0) is None  # câu chào: chưa có lượt người dùng
    tracker.vad_stopped(at=5.0, stop_secs=0.2)
    tracker.bot_started(at=6.0)
    assert tracker.bot_started(at=6.01) is None  # frame upstream/downstream của cùng lượt
    assert len(records) == 1


def test_user_resuming_speech_restarts_the_turn():
    tracker, records = make_tracker()
    tracker.vad_stopped(at=5.0, stop_secs=0.2)
    tracker.user_started()  # ngập ngừng rồi nói tiếp
    tracker.vad_stopped(at=8.0, stop_secs=0.2)
    tracker.bot_started(at=9.0)
    assert records[0]["latency_s"] == 1.2


def test_without_turn_confirmation_turn_wait_is_zero():
    tracker, records = make_tracker()
    tracker.vad_stopped(at=5.0, stop_secs=0.6)
    tracker.bot_started(at=6.6)
    assert records[0]["turn_wait_s"] == 0.0 and records[0]["latency_s"] == 2.2


async def test_observer_maps_pipecat_frames_to_tracker():
    from pipecat.frames.frames import (
        BotStartedSpeakingFrame,
        UserStoppedSpeakingFrame,
        VADUserStartedSpeakingFrame,
        VADUserStoppedSpeakingFrame,
    )
    from pipecat.processors.frame_processor import FrameDirection

    times = iter([20.4, 21.0])  # lần lượt cho UserStoppedSpeaking và BotStartedSpeaking
    records: list[dict] = []
    observer = make_latency_observer(records.append, clock=lambda: next(times))
    assert observer.observe_every_push is False  # mỗi frame chỉ tính một lần
    down, up = FrameDirection.DOWNSTREAM, FrameDirection.UPSTREAM
    for frame, direction in [
        (VADUserStartedSpeakingFrame(), down),
        (VADUserStoppedSpeakingFrame(stop_secs=0.2, timestamp=20.2), down),
        # Bản broadcast ngược chiều của cùng sự kiện: phải bị bỏ qua.
        (VADUserStoppedSpeakingFrame(stop_secs=0.2, timestamp=20.25), up),
        (UserStoppedSpeakingFrame(), down),
        (BotStartedSpeakingFrame(), up),
        (BotStartedSpeakingFrame(), down),
    ]:
        await observer.on_push_frame(SimpleNamespace(frame=frame, direction=direction))
    assert records == [
        {"latency_s": 1.0, "vad_wait_s": 0.2, "turn_wait_s": 0.2, "response_s": 0.6}
    ]


def test_percentile_nearest_rank_and_summary():
    values = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
    assert percentile(values, 90) == 9.0
    assert percentile(values, 50) == 5.0
    rows = [{"latency_s": v, "vad_wait_s": 0.2, "turn_wait_s": 0.1, "response_s": v - 0.3}
            for v in values]
    stats = summarize(rows)
    assert stats["n"] == 10 and stats["mean"] == pytest.approx(5.5) and stats["p90"] == 9.0
    assert summarize([]) == {"n": 0}


def test_session_config_logged_without_secrets(base_env, tmp_path):
    cfg = load_config(base_env)
    log = TranscriptLogger("abc", log_dir=tmp_path)
    log.event("session", config=cfg.log_summary())
    log.event("latency", latency_s=1.2, vad_wait_s=0.2, turn_wait_s=0.1, response_s=0.9)
    text = log.path.read_text(encoding="utf-8")
    assert base_env["OPENAI_API_KEY"] not in text and "API_KEY" not in text
    roles = [r["role"] for r in read_transcript(log.path)]
    assert roles == ["session", "latency"]


def write_session(path, config, latencies, interrupted=0):
    lines = [{"role": "session", "config": config}]
    lines += [{"role": "user", "text": "câu hỏi"} for _ in latencies]
    lines += [{"role": "assistant", "text": "x", "interrupted": True} for _ in range(interrupted)]
    lines += [
        {"role": "latency", "latency_s": v, "vad_wait_s": 0.2, "turn_wait_s": 0.1,
         "response_s": v - 0.3}
        for v in latencies
    ]
    path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in lines), encoding="utf-8")


def test_latency_command_reports_mean_and_p90(tmp_path, capsys):
    write_session(tmp_path / "transcript-a.jsonl", {"vad_stop_secs": 0.2}, [1.0, 2.0, 3.0])
    write_session(tmp_path / "transcript-b.jsonl", {"vad_stop_secs": 0.6}, [4.0])
    assert main(["latency", str(tmp_path / "transcript-*.jsonl")]) == 0
    out = capsys.readouterr().out
    assert "TB=2.00s" in out and "TB=4.00s" in out  # từng phiên
    assert "TỔNG       n=4   TB=2.50s" in out and "p90=4.00s" in out


def test_latency_command_groups_sessions_by_config(tmp_path, capsys):
    write_session(tmp_path / "transcript-a.jsonl", {"vad_stop_secs": 0.6}, [1.0])
    write_session(tmp_path / "transcript-b.jsonl", {"vad_stop_secs": 0.6}, [3.0])
    assert main(["latency", "--by-config", str(tmp_path / "transcript-*.jsonl")]) == 0
    out = capsys.readouterr().out
    assert "cấu hình 0 n=2   TB=2.00s" in out and "cấu hình 1" not in out


def test_latency_command_without_files_fails(tmp_path, capsys):
    assert main(["latency", str(tmp_path / "nothing-*.jsonl")]) == 1
    assert expand_paths([str(tmp_path / "nothing-*.jsonl")]) == []
