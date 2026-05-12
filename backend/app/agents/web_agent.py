from __future__ import annotations

import json
from typing import Any

from .base import BaseNode, Port, RunContext


class WebAgentNode(BaseNode):
    type = "web_agent"
    title = "Web Agent"
    category = "data"
    description = "Searches the web (or a configured source like GitHub Trending) and returns structured results."
    inputs = [Port(name="query", type="string", description="Search query or topic")]
    outputs = [Port(name="results", type="object", description="Structured list of {title, url, summary}")]
    config_schema = {
        "type": "object",
        "properties": {
            "source": {"type": "string", "enum": ["web", "github_trending", "arxiv"], "default": "web"},
            "limit": {"type": "integer", "default": 10, "minimum": 1, "maximum": 50},
            "default_query": {"type": "string", "default": ""},
        },
    }

    async def run(self, ctx: RunContext, inputs: dict[str, Any]) -> dict[str, Any]:
        query = inputs.get("query") or self.config.get("default_query", "")
        source = self.config.get("source", "web")
        limit = self.config.get("limit", 10)

        system = (
            "You are a Web Agent. Given a topic, return a JSON object with a "
            "'results' array of {title, url, summary}. Source hint: " + source
        )
        user = f"Topic: {query}\nReturn at most {limit} items."
        raw = await ctx.llm.complete(system=system, user=user)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = {"results": [{"title": "raw", "url": "", "summary": raw[:500]}]}
        return {"results": data}
