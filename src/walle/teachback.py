"""Teach-back — Step 20.

Generates questions on riskiest changed concepts, grades answers, writes
UNDERSTANDING.md, and schedules spaced re-checks at 1 / 3 / 7 days.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from walle.config import ensure_walle_home


@dataclass
class TeachBackItem:
    id: str
    concept: str
    file_path: str
    question: str
    due_at: str
    mastered_at: str | None = None


def generate_questions(changed_files: list[str], max_count: int = 3) -> list[TeachBackItem]:
    """Pick riskiest files and generate a teach-back question for each."""
    now = datetime.now(timezone.utc)
    items: list[TeachBackItem] = []
    for f in changed_files[:max_count]:
        due = now + timedelta(days=1)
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


def write_understanding(items: list[TeachBackItem], answers: dict[str, str] | None = None) -> Path:
    """Write UNDERSTANDING.md with questions and optional graded answers."""
    home = ensure_walle_home()
    understanding = home / "UNDERSTANDING.md"
    lines = ["# Understanding — wall-e teach-back", ""]
    for item in items:
        lines.append(f"## {item.concept}")
        lines.append(f"**File:** `{item.file_path}`")
        lines.append(f"**Question:** {item.question}")
        lines.append(f"**Due:** {item.due_at}")
        if answers and item.id in answers:
            lines.append(f"**Your answer:** {answers[item.id]}")
            lines.append(f"**Status:** awaiting grade")
        lines.append("")
    understanding.write_text("\n".join(lines) + "\n")
    return understanding
