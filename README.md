# Agent Canvas

> A local-first visual builder for AI agents. Drag your tools, connect the logic, run autonomous workflows.

Agent Canvas lets you compose autonomous AI workflows by dragging nodes on a canvas — no YAML, no boilerplate. It runs locally with SQLite persistence, streams live execution logs over WebSocket, and can call real Claude models or run in fully offline mock mode.

## Why

LLM agent frameworks (LangChain, LlamaIndex, AutoGen, …) are powerful but mostly code-first. Non-engineers can't iterate quickly, and engineers spend too much time wiring glue code. Agent Canvas treats *agents and tools as nodes*, *data flow as edges*, and *runs as first-class records* — so designing, debugging, and re-running an autonomous workflow becomes as natural as drawing on a whiteboard.

## Core scenarios

### 1. Daily automation
```
Web Agent (GitHub Trending)  →  Data Analyst (growth chart)  →  RAG (store to KB)  →  Slack (push digest)
```
Run it on a schedule and get a daily “what's hot + how it compares to last week” digest in Slack.

### 2. Deep research
```
Web Agent (search 10 papers)  →  RAG (extract key points)  →  Data Analyst (topic clustering)  →  Markdown report
```
Hand the canvas a topic, get back a structured Markdown report with clusters, citations, and a one-page summary.

Both scenarios ship as seed workflows — open the app and click **Run** to see them execute end-to-end.

## Features

- **Visual canvas** powered by React Flow — drag, connect, configure.
- **Local-first** — SQLite for workflows/runs, embedded Chroma (or in-memory fallback) for RAG.
- **Real or mock execution** — flip `LLM_MODE=real|mock` in `.env`. Mock is deterministic and offline; real talks to Claude via the official Anthropic SDK with prompt caching enabled.
- **Live run panel** — every node's status, input, output, and timing streamed over WebSocket.
- **Run history** — every execution persisted, browsable from the History tab with input/output drill-down per node.
- **Control flow** — `Trigger` and `Branch` nodes; nodes downstream of an untaken branch are automatically skipped.
- **Pluggable node types** — Trigger, Web Agent, Data Analyst, RAG, Branch, Slack — with a typed protocol to add your own.
- **One-command deploy** — `docker compose up` brings up Chroma + backend + frontend behind nginx.

## Architecture

```
┌──────────────────────────────┐         ┌──────────────────────────────────────┐
│  Frontend (Vite + React)     │ HTTP/WS │  Backend (FastAPI)                   │
│  - React Flow canvas         │◀───────▶│  - Workflow CRUD                     │
│  - Node palette              │         │  - Execution engine (DAG scheduler)  │
│  - Property panel            │         │  - Agent registry                    │
│  - Run / history panels      │         │  - WebSocket log stream              │
└──────────────────────────────┘         │  - SQLite (workflows, runs, logs)    │
                                         └──────────────────────────────────────┘
```

See [`docs/architecture.md`](docs/architecture.md) for the node protocol and execution model.

## Quick start

### Option A — Docker (recommended)

```bash
git clone https://github.com/<you>/agent-canvas.git
cd agent-canvas
docker compose up --build
```

Open http://localhost:5173. Backend is at http://localhost:8000, Chroma at http://localhost:8001. Set `LLM_MODE=real` and `ANTHROPIC_API_KEY=...` in your shell or a `.env` file before bringing the stack up to use real Claude calls.

### Option B — Local dev

#### Prerequisites

- Python 3.10+
- Node.js 18+
- (Optional) `ANTHROPIC_API_KEY` for real LLM mode

#### Backend

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env   # edit if you want LLM_MODE=real
uvicorn app.main:app --reload --port 8000
```

The first run seeds the database with three example workflows. Without a Chroma server reachable, the RAG node falls back to an in-process memory store (good enough for demos and tests).

#### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 and pick a workflow from the sidebar, or build your own.

## Configuration

`backend/.env`:

| Var | Default | Description |
|-----|---------|-------------|
| `LLM_MODE` | `mock` | `mock` or `real` |
| `ANTHROPIC_API_KEY` | — | Required when `LLM_MODE=real` |
| `ANTHROPIC_MODEL` | `claude-sonnet-4-6` | Claude model id |
| `DATABASE_URL` | `sqlite:///./agent_canvas.db` | SQLAlchemy URL |
| `SLACK_WEBHOOK_URL` | — | Optional — when unset, Slack node prints to stdout |
| `CHROMA_MODE` | `local` | `local` (in-memory fallback) or `http` (talk to a chromadb server) |
| `CHROMA_HOST` | `localhost` | Chroma server host when `CHROMA_MODE=http` |
| `CHROMA_PORT` | `8001` | Chroma server port |

## Project layout

```
agent-canvas/
├── backend/
│   ├── app/
│   │   ├── agents/         # node implementations (web, analyst, rag, slack)
│   │   ├── engine/         # DAG executor, event bus
│   │   ├── routers/        # FastAPI routes
│   │   ├── seeds/          # seed workflows
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── nodes/
│   │   ├── store/
│   │   ├── api/
│   │   └── App.tsx
│   └── package.json
└── docs/
```

## Roadmap

- [ ] Scheduled / cron-triggered workflows
- [ ] Loop / map-fanout node
- [ ] Tauri desktop bundle
- [ ] Plugin SDK for third-party node packs

## License

MIT — see [LICENSE](LICENSE).
