from __future__ import annotations

from sqlalchemy.orm import Session

from ..models import Workflow


DAILY_AUTOMATION = {
    "name": "Daily Automation: GitHub Trending Digest",
    "description": (
        "Web Agent fetches GitHub Trending → Data Analyst draws a growth chart "
        "→ RAG stores the digest → Slack posts it."
    ),
    "graph": {
        "nodes": [
            {"id": "n_web", "type": "web_agent", "position": {"x": 80, "y": 120},
             "config": {"source": "github_trending", "limit": 10, "default_query": "trending repos this week"},
             "label": "GitHub Trending"},
            {"id": "n_analyst", "type": "data_analyst", "position": {"x": 380, "y": 120},
             "config": {"task": "growth_compare", "instruction": "Compare this week vs last week."},
             "label": "Growth Chart"},
            {"id": "n_rag", "type": "rag", "position": {"x": 680, "y": 120},
             "config": {"mode": "store", "collection": "daily_digest"},
             "label": "Knowledge Base"},
            {"id": "n_slack", "type": "slack", "position": {"x": 980, "y": 120},
             "config": {"channel": "#daily", "title": "GitHub Trending — daily digest"},
             "label": "Slack Push"},
        ],
        "edges": [
            {"id": "e1", "source": "n_web", "target": "n_analyst",
             "source_handle": "results", "target_handle": "data"},
            {"id": "e2", "source": "n_analyst", "target": "n_rag",
             "source_handle": "insights", "target_handle": "payload"},
            {"id": "e3", "source": "n_rag", "target": "n_slack",
             "source_handle": "key_points", "target_handle": "message"},
        ],
    },
}


DEEP_RESEARCH = {
    "name": "Deep Research: Topic Report",
    "description": (
        "Web Agent searches 10 papers → RAG extracts key points → "
        "Data Analyst clusters topics → Markdown-style report is pushed to Slack."
    ),
    "graph": {
        "nodes": [
            {"id": "n_search", "type": "web_agent", "position": {"x": 80, "y": 120},
             "config": {"source": "arxiv", "limit": 10, "default_query": "agentic LLM workflows"},
             "label": "Paper Search"},
            {"id": "n_extract", "type": "rag", "position": {"x": 380, "y": 120},
             "config": {"mode": "extract", "collection": "papers"},
             "label": "Key Point Extraction"},
            {"id": "n_cluster", "type": "data_analyst", "position": {"x": 680, "y": 120},
             "config": {"task": "topic_cluster", "instruction": "Group key points into 3-5 themes."},
             "label": "Topic Clustering"},
            {"id": "n_report", "type": "slack", "position": {"x": 980, "y": 120},
             "config": {"channel": "#research", "title": "Deep research report"},
             "label": "Markdown Report"},
        ],
        "edges": [
            {"id": "e1", "source": "n_search", "target": "n_extract",
             "source_handle": "results", "target_handle": "payload"},
            {"id": "e2", "source": "n_extract", "target": "n_cluster",
             "source_handle": "key_points", "target_handle": "data"},
            {"id": "e3", "source": "n_cluster", "target": "n_report",
             "source_handle": "insights", "target_handle": "message"},
        ],
    },
}


GATED_DIGEST = {
    "name": "Gated Digest: branch on insight content",
    "description": (
        "Trigger → Web Agent → Analyst → Branch tests whether the first insight "
        "contains 'moonshot'. With mock data it does not, so the alert path is "
        "skipped (greyed out) and the digest path is taken — exactly what you'd "
        "see in real-life conditional routing."
    ),
    "graph": {
        "nodes": [
            {"id": "n_trigger", "type": "trigger", "position": {"x": 60, "y": 200},
             "config": {"kind": "manual", "payload": "weekly digest"},
             "label": "Manual Trigger"},
            {"id": "n_web", "type": "web_agent", "position": {"x": 280, "y": 200},
             "config": {"source": "github_trending", "limit": 10, "default_query": "trending repos"},
             "label": "Fetch Trending"},
            {"id": "n_analyst", "type": "data_analyst", "position": {"x": 520, "y": 200},
             "config": {"task": "growth_compare", "instruction": "Flag movers > 20%."},
             "label": "Analyze"},
            {"id": "n_branch", "type": "branch", "position": {"x": 780, "y": 200},
             "config": {"path": "0", "operator": "contains", "compare_to": "moonshot"},
             "label": "Contains 'moonshot'?"},
            {"id": "n_alert", "type": "slack", "position": {"x": 1040, "y": 80},
             "config": {"channel": "#alerts", "title": "BIG MOVER ALERT"},
             "label": "Alert (true path)"},
            {"id": "n_digest", "type": "rag", "position": {"x": 1040, "y": 320},
             "config": {"mode": "store", "collection": "digests"},
             "label": "Store Digest (false path)"},
            {"id": "n_recap", "type": "slack", "position": {"x": 1280, "y": 320},
             "config": {"channel": "#daily", "title": "Daily recap"},
             "label": "Daily Recap"},
        ],
        "edges": [
            {"id": "e1", "source": "n_trigger", "target": "n_web",
             "source_handle": "payload", "target_handle": "query"},
            {"id": "e2", "source": "n_web", "target": "n_analyst",
             "source_handle": "results", "target_handle": "data"},
            {"id": "e3", "source": "n_analyst", "target": "n_branch",
             "source_handle": "insights", "target_handle": "value"},
            {"id": "e4", "source": "n_branch", "target": "n_alert",
             "source_handle": "true", "target_handle": "message"},
            {"id": "e5", "source": "n_branch", "target": "n_digest",
             "source_handle": "false", "target_handle": "payload"},
            {"id": "e6", "source": "n_digest", "target": "n_recap",
             "source_handle": "key_points", "target_handle": "message"},
        ],
    },
}


SEEDS = [DAILY_AUTOMATION, DEEP_RESEARCH, GATED_DIGEST]


def seed_if_empty(db: Session) -> None:
    if db.query(Workflow).count() > 0:
        return
    for s in SEEDS:
        db.add(Workflow(name=s["name"], description=s["description"], graph_json=s["graph"]))
    db.commit()
