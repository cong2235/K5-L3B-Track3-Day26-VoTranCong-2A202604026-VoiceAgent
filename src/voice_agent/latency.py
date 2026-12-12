"""Đo latency từng lượt: từ lúc người dùng ngừng nói đến lúc bot bắt đầu phát âm thanh.

Mốc "ngừng nói" lấy từ ``VADUserStoppedSpeakingFrame``: VAD chỉ báo dừng sau khi đã im lặng
``stop_secs`` giây, nên thời điểm người dùng thật sự ngừng nói là ``timestamp - stop_secs``.
Mốc "bot nói" là ``BotStartedSpeakingFrame`` đầu tiên sau đó (transport output phát khi gửi
khung âm thanh đầu tiên).

``TurnLatencyTracker`` là logic thuần Python (test được offline);
``TurnLatencyObserver`` chỉ là lớp mỏng nối nó vào observer của Pipecat.
"""

from __future__ import annotations

import glob
import json
import math
import time
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

LatencyCallback = Callable[[dict[str, float]], None]


class TurnLatencyTracker:
    """Ghép các mốc thời gian của một lượt; mỗi lượt người dùng cho ra tối đa một bản ghi."""

    def __init__(self, on_latency: LatencyCallback):
        self._on_latency = on_latency
        self._speech_end: float | None = None
        self._vad_stop: float | None = None
        self._turn_end: float | None = None

    def user_started(self) -> None:
        # Người dùng nói tiếp: lần dừng trước chưa phải là kết thúc lượt.
        self._speech_end = self._vad_stop = self._turn_end = None

    def vad_stopped(self, at: float, stop_secs: float) -> None:
        self._vad_stop = at
        self._speech_end = at - stop_secs
        self._turn_end = None

    def turn_stopped(self, at: float) -> None:
        """Bộ phát hiện lượt (smart-turn) xác nhận người dùng đã nói xong."""
        if self._speech_end is not None:
            self._turn_end = at

    def bot_started(self, at: float) -> dict[str, float] | None:
        """Bot phát âm thanh đầu tiên. Bỏ qua câu chào và các frame trùng của cùng lượt."""
        if self._speech_end is None or self._vad_stop is None:
            return None
        turn_end = self._turn_end if self._turn_end is not None else self._vad_stop
        record = {
            "latency_s": round(at - self._speech_end, 3),
            "vad_wait_s": round(self._vad_stop - self._speech_end, 3),
            "turn_wait_s": round(turn_end - self._vad_stop, 3),
            "response_s": round(at - turn_end, 3),
        }
        self._speech_end = self._vad_stop = self._turn_end = None
        self._on_latency(record)
        return record


def _make_observer_class():
    from pipecat.frames.frames import (
        BotStartedSpeakingFrame,
        UserStoppedSpeakingFrame,
        VADUserStartedSpeakingFrame,
        VADUserStoppedSpeakingFrame,
    )
    from pipecat.observers.base_observer import BaseObserver, FramePushed
    from pipecat.processors.frame_processor import FrameDirection

    class TurnLatencyObserver(BaseObserver):
        """Observer Pipecat: chuyển frame thành mốc thời gian cho ``TurnLatencyTracker``."""

        def __init__(self, on_latency: LatencyCallback, clock: Callable[[], float] = time.time):
            super().__init__(observe_every_push=False)
            self.tracker = TurnLatencyTracker(on_latency)
            self._clock = clock

        async def on_push_frame(self, data: FramePushed):
            # Các frame này được broadcast cả hai chiều (hai frame riêng, timestamp lệch nhau):
            # chỉ tính bản đi xuôi chiều pipeline để mỗi sự kiện được đếm một lần.
            if data.direction != FrameDirection.DOWNSTREAM:
                return
            frame = data.frame
            if isinstance(frame, VADUserStartedSpeakingFrame):
                self.tracker.user_started()
            elif isinstance(frame, VADUserStoppedSpeakingFrame):
                self.tracker.vad_stopped(frame.timestamp, frame.stop_secs)
            elif isinstance(frame, UserStoppedSpeakingFrame):
                self.tracker.turn_stopped(self._clock())
            elif isinstance(frame, BotStartedSpeakingFrame):
                self.tracker.bot_started(self._clock())

    return TurnLatencyObserver


def make_latency_observer(on_latency: LatencyCallback, clock: Callable[[], float] = time.time):
    """Tạo observer (import Pipecat muộn để module này vẫn dùng được khi không có Pipecat)."""
    return _make_observer_class()(on_latency, clock)


# ------------------------------------------------------------------ đọc + tổng hợp log
def expand_paths(patterns: Iterable[str]) -> list[Path]:
    """Mở rộng glob trong code, vì PowerShell không tự mở rộng ``logs/transcript-*.jsonl``."""
    paths: list[Path] = []
    for pattern in patterns:
        matches = sorted(glob.glob(pattern)) or ([pattern] if Path(pattern).exists() else [])
        paths.extend(Path(m) for m in matches)
    return list(dict.fromkeys(paths))


def load_session(path: Path) -> dict[str, Any]:
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    config = next((r.get("config", {}) for r in records if r.get("role") == "session"), {})
    return {
        "path": path,
        "config": config,
        "latencies": [r for r in records if r.get("role") == "latency"],
        "user_turns": sum(r.get("role") == "user" for r in records),
        "interrupted": sum(bool(r.get("interrupted")) for r in records),
    }


def percentile(values: list[float], pct: float) -> float:
    """Percentile kiểu nearest-rank (p90 của 10 giá trị là giá trị lớn thứ 9)."""
    if not values:
        return math.nan
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return ordered[rank - 1]


def summarize(latencies: list[dict[str, float]]) -> dict[str, float]:
    values = [r["latency_s"] for r in latencies]
    if not values:
        return {"n": 0}

    def mean(key: str) -> float:
        return sum(r[key] for r in latencies) / len(latencies)

    return {
        "n": len(values),
        "mean": sum(values) / len(values),
        "p50": percentile(values, 50),
        "p90": percentile(values, 90),
        "max": max(values),
        "vad_wait": mean("vad_wait_s"),
        "turn_wait": mean("turn_wait_s"),
        "response": mean("response_s"),
    }
