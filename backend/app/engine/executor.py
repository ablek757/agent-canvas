from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from ..agents import get_node_class
from ..agents.base import RunContext
from ..database import SessionLocal
from ..llm import LLMClient
from ..models import NodeLog, Run, Workflow
from ..timeutil import utcnow
from .dag import topo_sort, upstream_edges
from .events import bus


async def execute_run(run_id: int) -> None:
    """Run the workflow attached to `run_id` to completion.

    Each node's status, input and output are persisted as `NodeLog` rows and
    published on the event bus so the WebSocket layer can stream them. Nodes
    on a non-selected Branch path are marked `skipped` and their downstream
    is propagated.
    """
    db: Session = SessionLocal()
    try:
        run = db.get(Run, run_id)
        if run is None:
            return
        workflow = db.get(Workflow, run.workflow_id)
        graph = workflow.graph_json or {}
        nodes: list[dict[str, Any]] = graph.get("nodes", [])
        edges: list[dict[str, Any]] = graph.get("edges", [])

        run.status = "running"
        run.started_at = utcnow()
        db.commit()
        await bus.publish(run_id, {"event": "run_started", "run_id": run_id})

        try:
            order = topo_sort(nodes, edges)
        except ValueError as e:
            run.status = "failed"
            run.error = str(e)
            run.finished_at = utcnow()
            db.commit()
            await bus.publish(run_id, {"event": "run_failed", "error": str(e)})
            return

        node_index = {n["id"]: n for n in nodes}
        outputs: dict[str, dict[str, Any]] = {}
        skipped: set[str] = set()
        llm = LLMClient()

        for node_id in order:
            node_def = node_index[node_id]
            ups = upstream_edges(node_id, edges)

            if ups and _all_upstream_dead(ups, outputs, skipped):
                skipped.add(node_id)
                log = NodeLog(
                    run_id=run_id,
                    node_id=node_id,
                    status="skipped",
                    input_json={},
                    started_at=utcnow(),
                    finished_at=utcnow(),
                    message="upstream branch not taken",
                )
                db.add(log)
                db.commit()
                await bus.publish(run_id, {
                    "event": "node_finished",
                    "node_id": node_id,
                    "status": "skipped",
                })
                continue

            inputs = _collect_inputs(node_id, edges, outputs, skipped)
            log = NodeLog(
                run_id=run_id,
                node_id=node_id,
                status="running",
                input_json=inputs,
                started_at=utcnow(),
            )
            db.add(log)
            db.commit()
            await bus.publish(run_id, {
                "event": "node_started", "node_id": node_id, "input": inputs,
            })

            try:
                cls = get_node_class(node_def["type"])
                instance = cls(config=node_def.get("config", {}))
                ctx = RunContext(run_id=run_id, node_id=node_id, llm=llm)
                result = await instance.run(ctx, inputs)
                outputs[node_id] = result
                log.status = "success"
                log.output_json = _safe_output(result)
                log.finished_at = utcnow()
                db.commit()
                await bus.publish(run_id, {
                    "event": "node_finished", "node_id": node_id,
                    "status": "success", "output": log.output_json,
                })
            except Exception as e:  # noqa: BLE001
                log.status = "failed"
                log.message = repr(e)
                log.finished_at = utcnow()
                run.status = "failed"
                run.error = repr(e)
                run.finished_at = utcnow()
                db.commit()
                await bus.publish(run_id, {
                    "event": "node_finished", "node_id": node_id,
                    "status": "failed", "error": repr(e),
                })
                await bus.publish(run_id, {"event": "run_failed", "error": repr(e)})
                return

        run.status = "success"
        run.finished_at = utcnow()
        db.commit()
        await bus.publish(run_id, {"event": "run_finished", "status": "success"})
    finally:
        db.close()


def _all_upstream_dead(
    ups: list[dict[str, Any]],
    outputs: dict[str, dict[str, Any]],
    skipped: set[str],
) -> bool:
    """A node is dead-skipped only when every upstream edge is unusable.

    An edge is unusable if its source was skipped, or its source produced no
    value on the requested handle.
    """
    for e in ups:
        src = e["source"]
        if src in skipped:
            continue
        src_out = outputs.get(src)
        if src_out is None:
            continue
        handle = e.get("source_handle")
        if handle is None:
            return False
        if handle in src_out and src_out[handle] is not None:
            return False
    return True


def _collect_inputs(
    node_id: str,
    edges: list[dict[str, Any]],
    outputs: dict[str, dict[str, Any]],
    skipped: set[str],
) -> dict[str, Any]:
    collected: dict[str, Any] = {}
    for e in upstream_edges(node_id, edges):
        if e["source"] in skipped:
            continue
        src_out = outputs.get(e["source"], {})
        src_handle = e.get("source_handle")
        tgt_handle = e.get("target_handle") or "input"
        if src_handle:
            if src_handle not in src_out or src_out[src_handle] is None:
                continue
            value: Any = src_out[src_handle]
        else:
            value = src_out
        collected[tgt_handle] = value
    return collected


def _safe_output(result: dict[str, Any]) -> dict[str, Any]:
    """Strip private keys (prefixed with `_`) before logging."""
    return {k: v for k, v in result.items() if not k.startswith("_")}

