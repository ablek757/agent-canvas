from __future__ import annotations

from collections import defaultdict, deque
from typing import Any


def topo_sort(nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> list[str]:
    """Kahn's algorithm. Raises ValueError on cycle."""
    node_ids = {n["id"] for n in nodes}
    indeg: dict[str, int] = {nid: 0 for nid in node_ids}
    adj: dict[str, list[str]] = defaultdict(list)
    for e in edges:
        if e["source"] not in node_ids or e["target"] not in node_ids:
            continue
        adj[e["source"]].append(e["target"])
        indeg[e["target"]] += 1

    queue: deque[str] = deque([nid for nid, d in indeg.items() if d == 0])
    order: list[str] = []
    while queue:
        nid = queue.popleft()
        order.append(nid)
        for nxt in adj[nid]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                queue.append(nxt)

    if len(order) != len(node_ids):
        raise ValueError("Workflow graph has a cycle")
    return order


def upstream_edges(node_id: str, edges: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [e for e in edges if e["target"] == node_id]
