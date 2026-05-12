from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class NodeData(BaseModel):
    id: str
    type: str
    position: dict[str, float] = Field(default_factory=lambda: {"x": 0, "y": 0})
    config: dict[str, Any] = Field(default_factory=dict)
    label: str | None = None


class EdgeData(BaseModel):
    id: str
    source: str
    target: str
    source_handle: str | None = None
    target_handle: str | None = None


class Graph(BaseModel):
    nodes: list[NodeData] = Field(default_factory=list)
    edges: list[EdgeData] = Field(default_factory=list)


class WorkflowCreate(BaseModel):
    name: str
    description: str = ""
    graph: Graph = Field(default_factory=Graph)


class WorkflowUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    graph: Graph | None = None


class WorkflowOut(BaseModel):
    id: int
    name: str
    description: str
    graph: Graph
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class NodeLogOut(BaseModel):
    id: int
    node_id: str
    status: str
    input: dict[str, Any] = Field(default_factory=dict, alias="input_json")
    output: dict[str, Any] = Field(default_factory=dict, alias="output_json")
    message: str
    started_at: datetime | None
    finished_at: datetime | None

    class Config:
        from_attributes = True
        populate_by_name = True


class RunOut(BaseModel):
    id: int
    workflow_id: int
    status: str
    started_at: datetime | None
    finished_at: datetime | None
    error: str
    node_logs: list[NodeLogOut] = Field(default_factory=list)

    class Config:
        from_attributes = True


class NodeTypeOut(BaseModel):
    type: str
    title: str
    category: str
    description: str
    inputs: list[dict[str, Any]]
    outputs: list[dict[str, Any]]
    config_schema: dict[str, Any]
