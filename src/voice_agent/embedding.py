"""Retrieval bằng embedding (bài nâng cao A).

``EmbeddingKnowledgeBase`` giữ nguyên interface ``search(query, top_k, min_score) -> list[Hit]``
của ``KnowledgeBase`` nên ``tools.py`` và ``evaluation.py`` không phải đổi. Mỗi mục được nhúng
từ "câu hỏi + câu trả lời"; điểm là cosine giữa vector câu hỏi của người dùng và vector mục.
Vector được cache ra file JSON theo sha256 của văn bản, nên chạy eval lần hai không gọi API.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Callable, Sequence
from pathlib import Path

from .config import PROJECT_ROOT, AgentConfig
from .knowledge import Entry, Hit, KnowledgeBase

Embedder = Callable[[list[str]], list[list[float]]]


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


class EmbeddingCache:
    """Cache vector theo (model, sha256 văn bản), lưu ra một file JSON."""

    def __init__(self, path: Path | None, model: str):
        self.path = path
        self.model = model
        self._data: dict[str, list[float]] = {}
        if path is not None and path.is_file():
            self._data = json.loads(path.read_text(encoding="utf-8"))

    def key(self, text: str) -> str:
        return hashlib.sha256(f"{self.model}\n{text}".encode()).hexdigest()

    def get_many(self, texts: list[str], embed: Embedder) -> list[list[float]]:
        missing = list(dict.fromkeys(t for t in texts if self.key(t) not in self._data))
        if missing:
            for text, vector in zip(missing, embed(missing), strict=True):
                self._data[self.key(text)] = vector
            self.save()
        return [self._data[self.key(t)] for t in texts]

    def save(self) -> None:
        if self.path is None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._data), encoding="utf-8")


def entry_text(entry: Entry) -> str:
    return f"{entry.question}\n{entry.answer}"


class EmbeddingKnowledgeBase(KnowledgeBase):
    def __init__(self, entries: list[Entry], embed: Embedder, cache: EmbeddingCache):
        super().__init__(entries)
        self._embed = embed
        self._cache = cache
        self._vectors = cache.get_many([entry_text(e) for e in entries], embed)

    def search(self, query: str, top_k: int = 3, min_score: float = 0.0) -> list[Hit]:
        if not query.strip():
            return []
        [qv] = self._cache.get_many([query.strip()], self._embed)
        scored = [(cosine(qv, v), e) for e, v in zip(self.entries, self._vectors, strict=True)]
        scored.sort(key=lambda t: t[0], reverse=True)
        return [Hit(e, s) for s, e in scored[:top_k] if s > 0 and s >= min_score]


def openai_embedder(api_key: str, model: str) -> Embedder:
    def embed(texts: list[str]) -> list[list[float]]:
        from openai import OpenAI

        response = OpenAI(api_key=api_key).embeddings.create(model=model, input=texts)
        return [item.embedding for item in sorted(response.data, key=lambda d: d.index)]

    return embed


CACHE_DIR = PROJECT_ROOT / ".cache"


def load_knowledge(cfg: AgentConfig, embed: Embedder | None = None) -> KnowledgeBase:
    """Tạo knowledge base theo ``KB_RETRIEVAL``: ``keyword`` (mặc định) hoặc ``embedding``."""
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    if cfg.kb_retrieval != "embedding":
        return kb
    model = cfg.kb_embedding_model
    if embed is None:
        embed = openai_embedder(cfg.api_key("openai"), model)
    cache = EmbeddingCache(CACHE_DIR / f"embeddings-{model}.json", model)
    return EmbeddingKnowledgeBase(kb.entries, embed, cache)
