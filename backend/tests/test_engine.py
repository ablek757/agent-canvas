import asyncio
import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_agent_canvas.db")
os.environ.setdefault("LLM_MODE", "mock")

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.engine.executor import execute_run  # noqa: E402
from app.models import Run, Workflow  # noqa: E402
from app.seeds import SEEDS  # noqa: E402


def setup_module(module):
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def _make_run(graph: dict) -> Run:
    db = SessionLocal()
    try:
        w = Workflow(name="t", description="", graph_json=graph)
        db.add(w)
        db.commit()
        db.refresh(w)
        run = Run(workflow_id=w.id, status="pending")
        db.add(run)
        db.commit()
        db.refresh(run)
        return run
    finally:
        db.close()


def test_engine_runs_daily_automation():
    run = _make_run(SEEDS[0]["graph"])
    asyncio.run(execute_run(run.id))

    db = SessionLocal()
    try:
        r = db.get(Run, run.id)
        assert r.status == "success", f"run failed: {r.error}"
        assert len(r.node_logs) == 4
        assert all(n.status == "success" for n in r.node_logs)
    finally:
        db.close()


def test_branch_skips_untaken_path():
    graph = {
        "nodes": [
            {"id": "t", "type": "trigger", "position": {"x": 0, "y": 0},
             "config": {"payload": "hello"}},
            {"id": "b", "type": "branch", "position": {"x": 200, "y": 0},
             "config": {"operator": "eq", "compare_to": "hello"}},
            {"id": "yes", "type": "slack", "position": {"x": 400, "y": -80},
             "config": {"channel": "#yes"}},
            {"id": "no", "type": "slack", "position": {"x": 400, "y": 80},
             "config": {"channel": "#no"}},
        ],
        "edges": [
            {"id": "e1", "source": "t", "target": "b",
             "source_handle": "payload", "target_handle": "value"},
            {"id": "e2", "source": "b", "target": "yes",
             "source_handle": "true", "target_handle": "message"},
            {"id": "e3", "source": "b", "target": "no",
             "source_handle": "false", "target_handle": "message"},
        ],
    }
    run = _make_run(graph)
    asyncio.run(execute_run(run.id))

    db = SessionLocal()
    try:
        r = db.get(Run, run.id)
        assert r.status == "success"
        statuses = {n.node_id: n.status for n in r.node_logs}
        assert statuses == {"t": "success", "b": "success", "yes": "success", "no": "skipped"}
    finally:
        db.close()


def test_rag_store_and_retrieve():
    graph = {
        "nodes": [
            {"id": "t", "type": "trigger", "position": {"x": 0, "y": 0},
             "config": {"payload": "Claude is an AI assistant by Anthropic."}},
            {"id": "store", "type": "rag", "position": {"x": 200, "y": 0},
             "config": {"mode": "store", "collection": "test_kb"}},
        ],
        "edges": [
            {"id": "e1", "source": "t", "target": "store",
             "source_handle": "payload", "target_handle": "payload"},
        ],
    }
    run = _make_run(graph)
    asyncio.run(execute_run(run.id))

    db = SessionLocal()
    try:
        r = db.get(Run, run.id)
        assert r.status == "success"
        store_log = next(n for n in r.node_logs if n.node_id == "store")
        assert store_log.output_json.get("doc_id")
    finally:
        db.close()
