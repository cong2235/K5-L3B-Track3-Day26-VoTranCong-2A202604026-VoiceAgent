"""Bài nâng cao A: retrieval bằng embedding, dùng embedder giả nên không gọi mạng."""

from __future__ import annotations

import dataclasses

import pytest

from voice_agent.config import ConfigError, load_config
from voice_agent.embedding import (
    EmbeddingCache,
    EmbeddingKnowledgeBase,
    cosine,
    load_knowledge,
)
from voice_agent.knowledge import Entry, KnowledgeBase

VOCAB = ("deadline", "điểm", "video", "key")


def fake_embed(calls: list[list[str]]):
    def embed(texts: list[str]) -> list[list[float]]:
        calls.append(list(texts))
        return [[float(text.lower().count(w)) + 0.01 for w in VOCAB] for text in texts]

    return embed


ENTRIES = [
    Entry("Deadline là mấy giờ?", "23h59, deadline theo giờ Việt Nam."),
    Entry("Mỗi phần bao nhiêu điểm?", "Thang điểm 100, điểm chia 5 phần."),
    Entry("Video quay gì?", "Video 1–2 phút, có tiếng."),
]


def test_cosine_basic():
    assert cosine([1, 0], [1, 0]) == pytest.approx(1.0)
    assert cosine([1, 0], [0, 1]) == pytest.approx(0.0)
    assert cosine([0, 0], [1, 1]) == 0.0


def test_search_keeps_interface_and_ranks_by_meaning():
    calls: list[list[str]] = []
    kb = EmbeddingKnowledgeBase(ENTRIES, fake_embed(calls), EmbeddingCache(None, "fake"))
    hits = kb.search("cho hỏi deadline", top_k=2)
    assert isinstance(kb, KnowledgeBase)
    assert hits[0].entry.question == "Deadline là mấy giờ?"
    assert len(hits) == 2 and hits[0].score >= hits[1].score
    assert all(0.0 <= h.score <= 1.0 for h in hits)


def test_min_score_filters_and_empty_query():
    kb = EmbeddingKnowledgeBase(ENTRIES, fake_embed([]), EmbeddingCache(None, "fake"))
    assert kb.search("   ") == []
    assert kb.search("video", top_k=3, min_score=0.99)[0].entry.question == "Video quay gì?"
    assert len(kb.search("video", top_k=3, min_score=0.99)) == 1


def test_cache_file_avoids_second_api_call(tmp_path):
    path = tmp_path / "emb.json"
    calls: list[list[str]] = []
    kb = EmbeddingKnowledgeBase(ENTRIES, fake_embed(calls), EmbeddingCache(path, "fake"))
    kb.search("video")
    kb.search("video")
    assert len(calls) == 2  # một lần cho các mục, một lần cho câu hỏi
    calls.clear()
    kb2 = EmbeddingKnowledgeBase(ENTRIES, fake_embed(calls), EmbeddingCache(path, "fake"))
    kb2.search("video")
    assert calls == []


def test_load_knowledge_defaults_to_keyword():
    cfg = load_config(env={"OPENAI_API_KEY": "sk-test-1234567890"})
    kb = load_knowledge(cfg)
    assert type(kb) is KnowledgeBase


def test_load_knowledge_embedding_uses_given_embedder(monkeypatch, tmp_path):
    import voice_agent.embedding as emb

    monkeypatch.setattr(emb, "CACHE_DIR", tmp_path)
    cfg = load_config(env={"OPENAI_API_KEY": "sk-test-1234567890"})
    cfg = dataclasses.replace(cfg, kb_retrieval="embedding")
    kb = load_knowledge(cfg, embed=fake_embed([]))
    assert isinstance(kb, EmbeddingKnowledgeBase)
    assert kb.search("deadline nộp bài")


def test_config_rejects_unknown_retrieval():
    cfg = load_config(env={"OPENAI_API_KEY": "sk-test-1234567890", "KB_RETRIEVAL": "vector"})
    with pytest.raises(ConfigError, match="KB_RETRIEVAL"):
        cfg.validate()
