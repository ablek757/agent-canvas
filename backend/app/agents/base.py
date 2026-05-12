from __future__ import annotations

from typing import Any
from pydantic import BaseModel


class Port(BaseModel):
    name: str
    type: str = "any"
    description: str = ""


class RunContext(BaseModel):
    run_id: int
    node_id: str
    log: Any = None
    llm: Any = None

    class Config:
        arbitrary_types_allowed = True


class BaseNode:
    type: str = "base"
    title: str = "Base"
    category: str = "core"
    description: str = ""
    inputs: list[Port] = []
    outputs: list[Port] = []
    config_schema: dict[str, Any] = {"type": "object", "properties": {}}

    def __init__(self, config: dict[str, Any] | None = None):
        self.config = config or {}

    async def run(self, ctx: RunContext, inputs: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @classmethod
    def descriptor(cls) -> dict[str, Any]:
        return {
            "type": cls.type,
            "title": cls.title,
            "category": cls.category,
            "description": cls.description,
            "inputs": [p.model_dump() for p in cls.inputs],
            "outputs": [p.model_dump() for p in cls.outputs],
            "config_schema": cls.config_schema,
        }
