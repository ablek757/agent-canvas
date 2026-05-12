from __future__ import annotations

import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..engine import bus

router = APIRouter()


@router.websocket("/ws/runs/{run_id}")
async def stream_run(websocket: WebSocket, run_id: int):
    await websocket.accept()
    queue = bus.subscribe(run_id)
    try:
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=30)
                await websocket.send_json(event)
                if event.get("event") in {"run_finished", "run_failed"}:
                    break
            except asyncio.TimeoutError:
                await websocket.send_json({"event": "ping"})
    except WebSocketDisconnect:
        pass
    finally:
        bus.unsubscribe(run_id, queue)
