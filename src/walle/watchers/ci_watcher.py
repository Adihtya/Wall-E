"""Watcher B — CI poller via `gh`: failure → spoken alert + likely cause (Step 26)."""

from __future__ import annotations

import asyncio
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from walle.config import ensure_walle_home
from walle.permissions import Tier
from walle.redaction import redact


def _gh(*args: str) -> str:
    proc = subprocess.run(["gh", *args], capture_output=True, text=True)
    return proc.stdout.strip()


def latest_run_status(repo: str = "") -> dict:
    """Get the latest CI run status for the current repo."""
    args = ["run", "list", "--limit", "1", "--json", "status,conclusion,workflowName,headBranch,url"]
    if repo:
        args.extend(["--repo", repo])
    out = _gh(*args)
    if not out:
        return {}
    try:
        data = json.loads(out)
        return data[0] if data else {}
    except json.JSONDecodeError:
        return {}


def run_details(run_id: int) -> str:
    """Get the failing job logs (shortened) for likely cause."""
    out = _gh("run", "view", str(run_id), "--log-failed", "--json", "logs")
    return redact(out[:2000])


async def poll_ci(interval: int = 60) -> None:
    """Poll CI every `interval` seconds; on new failure, print alert."""
    last_seen: int | None = None
    while True:
        try:
            run = latest_run_status()
            run_id = run.get("databaseId")
            if run_id and run_id != last_seen:
                last_seen = run_id
                conclusion = run.get("conclusion")
                status = run.get("status")
                if conclusion == "failure":
                    url = run.get("url", "")
                    logs = run_details(run_id)
                    alert = (
                        f"[CI ALERT] Build failed: {run.get('workflowName')} on {run.get('headBranch')}\n"
                        f"Run: {url}\n"
                        f"Likely cause (truncated logs): {logs[:500]}"
                    )
                    print(alert)
        except Exception as exc:  # pragma: no cover - watcher must not crash
            print(f"[CI watcher] error: {exc}")
        await asyncio.sleep(interval)
