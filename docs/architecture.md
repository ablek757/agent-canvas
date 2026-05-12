# Architecture

## Concepts

- **Workflow** — a DAG of nodes plus directed edges, persisted as JSON in SQLite.
- **Node** — an instance of a *node type* on the canvas, with `id`, `type`, `position`, and `config`.
- **Node type** — a backend-registered class that declares `inputs`, `outputs`, `config_schema`, and an async `run(ctx, inputs)` method.
- **Run** — one execution of a workflow. Stores status, started_at, finished_at, and per-node logs.

## Execution model

1. Client `POST /workflows/{id}/run` creates a `Run` row and returns `run_id`.
2. The engine topologically sorts nodes and walks them in dependency order.
3. For each node, the engine collects upstream outputs (keyed by source `node_id.output_name`), invokes `run`, persists a `NodeLog`, and broadcasts a `node_event` over WebSocket.
4. Client subscribes to `WS /ws/runs/{run_id}` and renders live status badges on the canvas.

The engine is intentionally simple — no retries, no parallel fan-out, no conditional branches in v1. Those are roadmap items.

## Node protocol

```python
class BaseNode:
    type: str
    title: str
    category: str
    inputs: list[Port]      # name + type hint
    outputs: list[Port]
    config_schema: dict     # JSON Schema for the property panel

    async def run(self, ctx: RunContext, inputs: dict) -> dict:
        ...
```

`ctx` exposes the logger, the LLM client (mock or real), and the run metadata. `inputs` is a dict keyed by input port name. The return dict is keyed by output port name.

## LLM modes

- **mock** — deterministic canned responses. Fast, offline, used by tests and the default dev experience.
- **real** — calls `claude-sonnet-4-6` (configurable) through the official Anthropic SDK, with prompt caching enabled on system prompts.

Switch via `LLM_MODE` in `.env`. No code changes required.

## Persistence

SQLite via SQLAlchemy. Three tables:

- `workflows(id, name, description, graph_json, created_at, updated_at)`
- `runs(id, workflow_id, status, started_at, finished_at, error)`
- `node_logs(id, run_id, node_id, status, input_json, output_json, started_at, finished_at, message)`
