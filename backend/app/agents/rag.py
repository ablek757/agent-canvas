from __future__ import annotations

import json
import uuid
from typing import Any

from .. import vectorstore
from .base import BaseNode, Port, RunContext


class RagNode(BaseNode):
    type = "rag"
    title = "RAG"
    category = "memory"
    description = (
        "Vector knowledge base backed by Chroma. Stores documents, retrieves "
        "by similarity, or extracts key points (LLM) and indexes them in one shot."
    )
    inputs = [Port(name="payload", type="object", description="Document(s) or query")]
    outputs = [
        Port(name="key_points", type="array", description="Extracted or retrieved snippets"),
        Port(name="doc_id", type="string", description="Document id when storing"),
    ]
    config_schema = {
        "type": "object",
        "properties": {
            "mode": {"type": "string", "enum": ["store", "retrieve", "extract"], "default": "extract"},
            "collection": {"type": "string", "default": "default"},
            "top_k": {"type": "integer", "default": 5, "minimum": 1, "maximum": 50},
            "query": {"type": "string", "default": ""},
        },
    }

    async def run(self, ctx: RunContext, inputs: dict[str, Any]) -> dict[str, Any]:
        mode = self.config.get("mode", "extract")
        collection = self.config.get("collection", "default")
        top_k = int(self.config.get("top_k", 5))
        payload = inputs.get("payload")

        if mode == "retrieve":
            query = inputs.get("query") or self.config.get("query") or _coerce_query(payload)
            hits = vectorstore.query_documents(collection, query or "", top_k)
            return {"key_points": hits, "doc_id": ""}

        if mode == "store":
            docs = vectorstore._flatten(payload)
            doc_id = uuid.uuid4().hex[:8]
            ids = vectorstore.store_documents(collection, docs, doc_id)
            return {"key_points": docs[: top_k], "doc_id": ids[0] if ids else ""}

        # extract — LLM extracts key points, then we index them
        system = (
            "You are a RAG Agent operating on collection '" + collection + "'. "
            "Extract a concise list of factual key points from the payload. "
            "Return JSON: {\"key_points\": string[]}."
        )
        user = f"Payload: {json.dumps(payload, ensure_ascii=False)[:4000]}"
        raw = await ctx.llm.complete(system=system, user=user)
        try:
            data = json.loads(raw)
            key_points = data.get("key_points", [])
            if not isinstance(key_points, list):
                key_points = [str(key_points)]
        except json.JSONDecodeError:
            key_points = [raw[:200]]

        doc_id = uuid.uuid4().hex[:8]
        ids = vectorstore.store_documents(collection, [str(p) for p in key_points], doc_id)
        return {"key_points": key_points, "doc_id": ids[0] if ids else ""}


def _coerce_query(payload: Any) -> str:
    if payload is None:
        return ""
    if isinstance(payload, str):
        return payload
    if isinstance(payload, dict):
        for k in ("query", "question", "text"):
            if k in payload:
                return str(payload[k])
    return json.dumps(payload, ensure_ascii=False)[:500]
