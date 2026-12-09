
import json
from datetime import datetime, timezone

from app.config import AUDIT_FILE


def log_event(team, tool, query, outcome):
    """Write one safe audit event as a JSONL record."""

    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "team": team,
        "tool": tool,
        "query": query,
        "outcome": outcome,
    }

    AUDIT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with AUDIT_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(event) + "\n")
