from __future__ import annotations

from typing import Type

from .base import BaseNode
from .branch import BranchNode
from .data_analyst import DataAnalystNode
from .rag import RagNode
from .slack import SlackNode
from .trigger import TriggerNode
from .web_agent import WebAgentNode


REGISTRY: dict[str, Type[BaseNode]] = {
    cls.type: cls
    for cls in (
        TriggerNode,
        WebAgentNode,
        DataAnalystNode,
        RagNode,
        BranchNode,
        SlackNode,
    )
}


def get_node_class(type_: str) -> Type[BaseNode]:
    if type_ not in REGISTRY:
        raise KeyError(f"Unknown node type: {type_}")
    return REGISTRY[type_]


def all_descriptors() -> list[dict]:
    return [cls.descriptor() for cls in REGISTRY.values()]
