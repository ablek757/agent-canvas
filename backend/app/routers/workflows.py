from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from ..agents import all_descriptors
from ..database import get_db
from ..engine.executor import execute_run
from ..models import Run, Workflow
from ..timeutil import utcnow
from ..schemas import (
    Graph,
    NodeTypeOut,
    RunOut,
    WorkflowCreate,
    WorkflowOut,
    WorkflowUpdate,
)

router = APIRouter()


def _to_out(w: Workflow) -> WorkflowOut:
    return WorkflowOut(
        id=w.id,
        name=w.name,
        description=w.description,
        graph=Graph.model_validate(w.graph_json or {"nodes": [], "edges": []}),
        created_at=w.created_at,
        updated_at=w.updated_at,
    )


@router.get("/node-types", response_model=list[NodeTypeOut])
def list_node_types():
    return all_descriptors()


@router.get("/workflows", response_model=list[WorkflowOut])
def list_workflows(db: Session = Depends(get_db)):
    return [_to_out(w) for w in db.query(Workflow).order_by(Workflow.id).all()]


@router.post("/workflows", response_model=WorkflowOut)
def create_workflow(payload: WorkflowCreate, db: Session = Depends(get_db)):
    w = Workflow(
        name=payload.name,
        description=payload.description,
        graph_json=payload.graph.model_dump(),
    )
    db.add(w)
    db.commit()
    db.refresh(w)
    return _to_out(w)


@router.get("/workflows/{wid}", response_model=WorkflowOut)
def get_workflow(wid: int, db: Session = Depends(get_db)):
    w = db.get(Workflow, wid)
    if not w:
        raise HTTPException(404, "workflow not found")
    return _to_out(w)


@router.patch("/workflows/{wid}", response_model=WorkflowOut)
def update_workflow(wid: int, payload: WorkflowUpdate, db: Session = Depends(get_db)):
    w = db.get(Workflow, wid)
    if not w:
        raise HTTPException(404, "workflow not found")
    if payload.name is not None:
        w.name = payload.name
    if payload.description is not None:
        w.description = payload.description
    if payload.graph is not None:
        w.graph_json = payload.graph.model_dump()
    w.updated_at = utcnow()
    db.commit()
    db.refresh(w)
    return _to_out(w)


@router.delete("/workflows/{wid}")
def delete_workflow(wid: int, db: Session = Depends(get_db)):
    w = db.get(Workflow, wid)
    if not w:
        raise HTTPException(404, "workflow not found")
    db.delete(w)
    db.commit()
    return {"ok": True}


@router.post("/workflows/{wid}/run", response_model=RunOut)
def run_workflow(wid: int, background: BackgroundTasks, db: Session = Depends(get_db)):
    w = db.get(Workflow, wid)
    if not w:
        raise HTTPException(404, "workflow not found")
    run = Run(workflow_id=wid, status="pending")
    db.add(run)
    db.commit()
    db.refresh(run)
    background.add_task(execute_run, run.id)
    return RunOut.model_validate(run)


@router.get("/workflows/{wid}/runs", response_model=list[RunOut])
def list_runs(wid: int, db: Session = Depends(get_db)):
    runs = (
        db.query(Run)
        .filter(Run.workflow_id == wid)
        .order_by(Run.id.desc())
        .limit(50)
        .all()
    )
    return [RunOut.model_validate(r) for r in runs]


@router.get("/runs/{rid}", response_model=RunOut)
def get_run(rid: int, db: Session = Depends(get_db)):
    r = db.get(Run, rid)
    if not r:
        raise HTTPException(404, "run not found")
    return RunOut.model_validate(r)
