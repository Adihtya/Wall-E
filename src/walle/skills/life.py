"""Life skill — Step 24.

Calendar + reminders via macOS osascript; morning brief aggregator.
"""

from __future__ import annotations

import subprocess
from datetime import datetime, timezone


def _osascript(script: str) -> str:
    proc = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    return proc.stdout.strip()


def calendar_today() -> str:
    """Today's calendar events (green tier)."""
    script = 'tell application "Calendar" to events of calendar "Home" whose start date is >= ((current date) - 1 * days) and start date <= ((current date) + 1 * days)'
    out = _osascript(script)
    return out or "no calendar events found"


def reminders_list() -> str:
    """Open reminders (green tier)."""
    script = 'tell application "Reminders" to name of every reminder'
    out = _osascript(script)
    return out or "no reminders"


def morning_brief() -> str:
    """Aggregated morning brief (green tier)."""
    now = datetime.now(timezone.utc).strftime("%A, %B %d")
    parts = [f"Good morning. Today is {now}."]
    parts.append("Calendar: " + calendar_today()[:300])
    parts.append("Reminders: " + reminders_list()[:300])
    return " | ".join(parts)
