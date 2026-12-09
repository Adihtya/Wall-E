"""Deterministic intent router — Step 14.

Keyword-based fast paths that skip the LLM entirely for common commands.
Returns (intent, args) or None when the LLM planner should handle it.
"""

from __future__ import annotations

import re
from typing import Any


def route(text: str) -> tuple[str, dict[str, Any]] | None:
    """Match common wall-e commands deterministically."""
    t = text.strip().lower()
    if not t:
        return None

    # wall-e, verify [what the agent did]
    m = re.search(r"\bverify\b", t)
    if m:
        return ("verify", {"scope": "last_session"})

    # wall-e, brief / morning brief
    if re.search(r"\bbrief\b", t) or re.search(r"\bmorning\b", t):
        return ("brief", {})

    # wall-e, listen / voice
    if re.search(r"\blisten\b", t):
        return ("listen", {})

    # wall-e, doctor
    if re.search(r"\bdoctor\b", t):
        return ("doctor", {})

    # wall-e, bench
    if re.search(r"\bbench\b", t):
        return ("bench", {})

    # wall-e, stop / cancel
    if re.search(r"\b(stop|cancel|abort)\b", t):
        return ("stop", {})

    # wall-e, help
    if re.search(r"\bhelp\b", t):
        return ("help", {})

    return None  # fall through to LLM planner
