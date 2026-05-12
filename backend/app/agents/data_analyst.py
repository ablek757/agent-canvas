from __future__ import annotations

import json
from typing import Any

from .base import BaseNode, Port, RunContext


class DataAnalystNode(BaseNode):
    type = "data_analyst"
    title = "Data Analyst"
    category = "compute"
    description = "Analyzes structured input — generates charts, comparisons, or topic clusters."
    inputs = [Port(name="data", type="object", description="Structured input from upstream node")]
    outputs = [
        Port(name="chart", type="object", description="Chart spec (kind/title/series)"),
        Port(name="insights", type="array", description="Bullet-point insights"),
    ]
    config_schema = {
        "type": "object",
        "properties": {
            "task": {"type": "string", "enum": ["growth_compare", "topic_cluster", "summary"], "default": "growth_compare"},
            "instruction": {"type": "string", "default": ""},
        },
    }

    async def run(self, ctx: RunContext, inputs: dict[str, Any]) -> dict[str, Any]:
        task = self.config.get("task", "growth_compare")
        instruction = self.config.get("instruction", "")
        payload = inputs.get("data", {})

        system = (
            "You are a Data Analyst. Return JSON with 'chart' (a chart spec) and "
            "'insights' (string array). Task: " + task
        )
        user = f"Instruction: {instruction}\nData: {json.dumps(payload)[:4000]}"
        raw = await ctx.llm.complete(system=system, user=user, max_tokens=1500)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = {"chart": {"kind": "text", "title": task, "series": []}, "insights": [raw[:300]]}
        return {
            "chart": data.get("chart", {}),
            "insights": data.get("insights", []),
        }
