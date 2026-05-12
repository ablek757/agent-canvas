from __future__ import annotations

from typing import Any

from .base import BaseNode, Port, RunContext


def _resolve_path(value: Any, path: str) -> Any:
    if not path:
        return value
    cur = value
    for part in path.split("."):
        if part == "":
            continue
        if isinstance(cur, dict):
            cur = cur.get(part)
        elif isinstance(cur, list):
            try:
                cur = cur[int(part)]
            except (ValueError, IndexError):
                return None
        else:
            return None
    return cur


def _evaluate(left: Any, op: str, right: Any) -> bool:
    if op == "truthy":
        return bool(left)
    if op == "falsy":
        return not bool(left)
    if op == "eq":
        return left == right
    if op == "ne":
        return left != right
    if op == "contains":
        try:
            return right in left
        except TypeError:
            return False
    try:
        if op == "gt":
            return float(left) > float(right)
        if op == "lt":
            return float(left) < float(right)
        if op == "gte":
            return float(left) >= float(right)
        if op == "lte":
            return float(left) <= float(right)
    except (TypeError, ValueError):
        return False
    return False


class BranchNode(BaseNode):
    type = "branch"
    title = "Branch"
    category = "control"
    description = (
        "Evaluates a condition on the incoming value and routes downstream "
        "via the 'true' or 'false' output. Subgraphs on the untaken branch "
        "are skipped."
    )
    inputs = [Port(name="value", type="any", description="Value to test")]
    outputs = [
        Port(name="true", type="any", description="Forwarded when condition holds"),
        Port(name="false", type="any", description="Forwarded when condition fails"),
    ]
    config_schema = {
        "type": "object",
        "properties": {
            "path": {"type": "string", "default": ""},
            "operator": {
                "type": "string",
                "enum": ["truthy", "falsy", "eq", "ne", "gt", "lt", "gte", "lte", "contains"],
                "default": "truthy",
            },
            "compare_to": {"type": "string", "default": ""},
        },
    }

    async def run(self, ctx: RunContext, inputs: dict[str, Any]) -> dict[str, Any]:
        value = inputs.get("value")
        path = self.config.get("path", "")
        op = self.config.get("operator", "truthy")
        compare_to_raw = self.config.get("compare_to", "")

        compare_to: Any = compare_to_raw
        if op in {"gt", "lt", "gte", "lte"}:
            try:
                compare_to = float(compare_to_raw)
            except (TypeError, ValueError):
                compare_to = 0.0

        target = _resolve_path(value, path)
        result = _evaluate(target, op, compare_to)
        if result:
            return {"true": value, "_branch": True}
        return {"false": value, "_branch": False}
