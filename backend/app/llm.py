from __future__ import annotations

import asyncio
import hashlib
import json
from typing import Any

from .config import settings


class LLMClient:
    """Thin wrapper over Anthropic SDK with a deterministic mock fallback.

    Real mode enables prompt caching on the system prompt to keep multi-step
    workflows cheap when the same agent runs repeatedly in one canvas.
    """

    def __init__(self, mode: str | None = None):
        self.mode = mode or settings.llm_mode
        self._client = None
        if self.mode == "real":
            try:
                import anthropic  # noqa: WPS433
            except ImportError as e:
                raise RuntimeError("anthropic package not installed") from e
            if not settings.anthropic_api_key:
                raise RuntimeError("ANTHROPIC_API_KEY is required for LLM_MODE=real")
            self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    async def complete(
        self,
        *,
        system: str,
        user: str,
        max_tokens: int = 1024,
    ) -> str:
        if self.mode == "mock":
            return _mock_response(system=system, user=user)
        return await asyncio.to_thread(self._complete_sync, system, user, max_tokens)

    def _complete_sync(self, system: str, user: str, max_tokens: int) -> str:
        msg = self._client.messages.create(
            model=settings.anthropic_model,
            max_tokens=max_tokens,
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user}],
        )
        parts: list[str] = []
        for block in msg.content:
            if getattr(block, "type", None) == "text":
                parts.append(block.text)
        return "".join(parts).strip()


def _mock_response(*, system: str, user: str) -> str:
    """Deterministic, useful-looking output for offline development.

    We key off the system prompt so each agent has a stable persona, and hash
    the user payload so identical inputs produce identical outputs.
    """
    digest = hashlib.sha1((system + "::" + user).encode("utf-8")).hexdigest()[:6]
    persona = _persona_key(system)
    if persona == "web":
        return json.dumps(_mock_web(digest, user))
    if persona == "analyst":
        return json.dumps(_mock_analyst(digest, user))
    if persona == "rag":
        return json.dumps(_mock_rag(digest, user))
    return f"[mock:{digest}] {user[:120]}"


def _persona_key(system: str) -> str:
    s = system.lower()
    if "web" in s or "search" in s or "browse" in s:
        return "web"
    if "analyst" in s or "chart" in s or "cluster" in s:
        return "analyst"
    if "rag" in s or "knowledge" in s or "retriev" in s:
        return "rag"
    return "generic"


def _mock_web(digest: str, query: str) -> dict[str, Any]:
    return {
        "query": query[:200],
        "results": [
            {"title": f"Trending repo #{i} ({digest})", "url": f"https://example.com/{digest}/{i}", "summary": f"Mock summary {i} for '{query[:40]}'."}
            for i in range(1, 6)
        ],
    }


def _mock_analyst(digest: str, payload: str) -> dict[str, Any]:
    return {
        "chart": {
            "kind": "bar",
            "title": f"Growth comparison ({digest})",
            "series": [{"name": "this_week", "values": [12, 18, 9, 22, 7]},
                       {"name": "last_week", "values": [10, 15, 11, 17, 6]}],
        },
        "insights": [
            "Top mover this week is item #4 (+29%).",
            "Average weekly growth: +14%.",
        ],
    }


def _mock_rag(digest: str, payload: str) -> dict[str, Any]:
    return {
        "stored": True,
        "doc_id": f"doc_{digest}",
        "key_points": [
            "Point A extracted from input.",
            "Point B extracted from input.",
            "Point C extracted from input.",
        ],
    }
