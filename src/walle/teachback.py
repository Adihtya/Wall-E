"""Teach-back — Steps 20 & 27.

Generates questions on riskiest changed concepts, writes UNDERSTANDING.md,
and schedules spaced re-checks at 1 / 3 / 7 days.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from walle.config import ensure_walle_home

SPACED_INTERVALS_DAYS = [1, 3, 7]


@dataclass
class TeachBackItem:
    id: str
    concept: str
    file_path: str
    question: str
    due_at: str
    interval_index: int = 0
    mastered_at: str | None = None
    answers: list[dict[str, Any]] = field(default_factory=list)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def generate_questions(changed_files: list[str], max_count: int = 3) -> list[TeachBackItem]:
    """Pick riskiest files and generate a teach-back question for each."""
    now = datetime.now(timezone.utc)
    items: list[TeachBackItem] = []
    for f in changed_files[:max_count]:
        due = now + timedelta(days=SPACED_INTERVALS_DAYS[0])
        items.append(
            TeachBackItem(
                id=f"tb-{len(items)}",
                concept=f"code in {f}",
                file_path=f,
                question=f"Explain what the changed code in `{f}` does and what breaks if it fails.",
                due_at=due.isoformat(),
            )
        )
    return items


def schedule_recheck(item: TeachBackItem, passed: bool) -> TeachBackItem:
    """Advance or reset the spaced interval based on whether the user passed."""
    now = datetime.now(timezone.utc)
    if passed:
        item.interval_index += 1
        if item.interval_index >= len(SPACED_INTERVALS_DAYS):
            item.mastered_at = _now()
            item.due_at = ""
        else:
            item.due_at = (
                now + timedelta(days=SPACED_INTERVALS_DAYS[item.interval_index])
            ).isoformat()
    else:
        item.interval_index = 0
        item.due_at = (now + timedelta(days=SPACED_INTERVALS_DAYS[0])).isoformat()
    return item


def write_understanding(items: list[TeachBackItem], answers: dict[str, str] | None = None) -> Path:
    """Write UNDERSTANDING.md with questions and optional graded answers."""
    home = ensure_walle_home()
    understanding = home / "UNDERSTANDING.md"
    lines = ["# Understanding — wall-e teach-back", ""]
    for item in items:
        lines.append(f"## {item.concept}")
        lines.append(f"**File:** `{item.file_path}`")
        lines.append(f"**Question:** {item.question}")
        lines.append(f"**Due:** {item.due_at or 'mastered'}")
        if answers and item.id in answers:
            lines.append(f"**Your answer:** {answers[item.id]}")
            lines.append(f"**Status:** awaiting grade")
        lines.append("")
    understanding.write_text("\n".join(lines) + "\n")
    return understanding


def due_items(items: list[TeachBackItem]) -> list[TeachBackItem]:
    """Return items whose due date has passed and are not yet mastered."""
    now = datetime.now(timezone.utc)
    due = []
    for item in items:
        if item.mastered_at:
            continue
        if not item.due_at:
            continue
        if datetime.fromisoformat(item.due_at) <= now:
            due.append(item)
    return due

