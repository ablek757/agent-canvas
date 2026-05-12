from __future__ import annotations

import json
import threading
from typing import Any

from .config import settings

_lock = threading.Lock()
_client = None
_collections: dict[str, Any] = {}
_memory: dict[str, list[tuple[str, str]]] = {}
_use_memory = False


def _try_get_client():
    """Connect to a chromadb HTTP server. Returns None if not available.

    `chromadb-client` is pure-Python and only supports HTTP, which is exactly
    what we want for docker-compose. Local dev without a chroma container
    transparently falls back to an in-process memory store.
    """
    global _client, _use_memory
    if _client is not None or _use_memory:
        return _client
    with _lock:
        if _client is not None or _use_memory:
            return _client
        try:
            import chromadb  # noqa: WPS433
            if settings.chroma_mode != "http":
                _use_memory = True
                return None
            client = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
            client.heartbeat()
            _client = client
            return _client
        except Exception:
            _use_memory = True
            return None


def _collection(name: str):
    client = _try_get_client()
    if client is None:
        _memory.setdefault(name, [])
        return None
    if name not in _collections:
        _collections[name] = client.get_or_create_collection(name)
    return _collections[name]


def _flatten(payload: Any) -> list[str]:
    if payload is None:
        return []
    if isinstance(payload, str):
        return [payload] if payload.strip() else []
    if isinstance(payload, list):
        out: list[str] = []
        for item in payload:
            out.extend(_flatten(item))
        return out
    if isinstance(payload, dict):
        for key in ("results", "key_points", "items", "documents"):
            if key in payload:
                return _flatten(payload[key])
        if "title" in payload or "summary" in payload or "url" in payload:
            parts = [str(payload.get(k, "")) for k in ("title", "summary", "url")]
            return [" — ".join(p for p in parts if p)]
        return [json.dumps(payload, ensure_ascii=False)]
    return [str(payload)]


def store_documents(collection: str, docs: list[str], doc_id_prefix: str) -> list[str]:
    if not docs:
        return []
    ids = [f"{doc_id_prefix}_{i}" for i in range(len(docs))]
    col = _collection(collection)
    if col is None:
        _memory[collection].extend(zip(ids, docs))
        return ids
    col.add(ids=ids, documents=docs)
    return ids


def query_documents(collection: str, query: str, top_k: int = 5) -> list[str]:
    col = _collection(collection)
    if col is None:
        stored = _memory.get(collection, [])
        q = (query or "").lower()
        ranked = sorted(stored, key=lambda kv: _score(kv[1], q), reverse=True)
        return [doc for _, doc in ranked[:top_k] if doc]
    if col.count() == 0:
        return []
    res = col.query(query_texts=[query], n_results=min(top_k, col.count()))
    docs = res.get("documents") or [[]]
    return docs[0] if docs else []


def backend_name() -> str:
    client = _try_get_client()
    return "chroma" if client is not None else "memory"


def _score(doc: str, query: str) -> int:
    """Naive lexical overlap used only by the memory fallback."""
    if not query:
        return 0
    text = doc.lower()
    return sum(1 for token in query.split() if token and token in text)
