from __future__ import annotations

import json
from typing import Any

import httpx

from ..config import settings
from .base import BaseNode, Port, RunContext


class SlackNode(BaseNode):
    type = "slack"
    title = "Slack"
    category = "output"
    description = "Pushes a message to Slack via webhook. Falls back to stdout when no webhook is configured."
    inputs = [Port(name="message", type="object", description="Text or structured payload to post")]
    outputs = [Port(name="delivered", type="boolean", description="Whether the message was delivered")]
    config_schema = {
        "type": "object",
        "properties": {
            "channel": {"type": "string", "default": "#general"},
            "title": {"type": "string", "default": "Agent Canvas update"},
        },
    }

    async def run(self, ctx: RunContext, inputs: dict[str, Any]) -> dict[str, Any]:
        title = self.config.get("title", "Agent Canvas update")
        channel = self.config.get("channel", "#general")
        message = inputs.get("message", "")
        text = message if isinstance(message, str) else json.dumps(message, indent=2)
        body = f"*{title}* ({channel})\n```{text[:3500]}```"

        if not settings.slack_webhook_url:
            print(f"[slack:mock] {body}")
            return {"delivered": True, "via": "stdout"}

        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.post(settings.slack_webhook_url, json={"text": body})
        return {"delivered": r.status_code < 300, "status": r.status_code}
