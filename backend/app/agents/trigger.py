from __future__ import annotations

from typing import Any

from .base import BaseNode, Port, RunContext


class TriggerNode(BaseNode):
    type = "trigger"
    title = "Trigger"
    category = "control"
    description = "Workflow entry point. Emits a configured payload to start the run."
    inputs: list[Port] = []
    outputs = [Port(name="payload", type="any", description="Payload forwarded downstream")]
    config_schema = {
        "type": "object",
        "properties": {
            "kind": {"type": "string", "enum": ["manual", "cron"], "default": "manual"},
            "cron": {"type": "string", "default": ""},
            "payload": {"type": "string", "default": ""},
        },
    }

    async def run(self, ctx: RunContext, inputs: dict[str, Any]) -> dict[str, Any]:
        payload = self.config.get("payload", "")
        return {"payload": payload}
