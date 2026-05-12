from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any


class EventBus:
    """In-process pub/sub with per-run replay buffer.

    A run can finish faster than the WebSocket client connects (especially in
    mock mode), so we keep every event published for a run and replay it to any
    subscriber that joins later. The buffer is dropped when the run terminates
    and all subscribers have drained.
    """

    def __init__(self):
        self._subscribers: dict[int, list[asyncio.Queue]] = defaultdict(list)
        self._history: dict[int, list[dict[str, Any]]] = defaultdict(list)
        self._terminal: set[int] = set()

    def subscribe(self, run_id: int) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue()
        for past in self._history.get(run_id, []):
            queue.put_nowait(past)
        self._subscribers[run_id].append(queue)
        return queue

    def unsubscribe(self, run_id: int, queue: asyncio.Queue) -> None:
        if queue in self._subscribers.get(run_id, []):
            self._subscribers[run_id].remove(queue)
        if (
            run_id in self._terminal
            and not self._subscribers.get(run_id)
        ):
            self._history.pop(run_id, None)
            self._subscribers.pop(run_id, None)
            self._terminal.discard(run_id)

    async def publish(self, run_id: int, event: dict[str, Any]) -> None:
        self._history[run_id].append(event)
        if event.get("event") in {"run_finished", "run_failed"}:
            self._terminal.add(run_id)
        for q in list(self._subscribers.get(run_id, [])):
            await q.put(event)


bus = EventBus()
