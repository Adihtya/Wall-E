"""Tool registry — Step 12.

Every capability registers here with name, description, permission tier, and
handler. The planner uses `describe_all()` to build LLM prompts; the executor
looks up handlers by name.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable

from walle.permissions import Tier

ToolTier = Tier  # backward-compatible alias


@dataclass
class Tool:
    name: str
    description: str
    tier: Tier = Tier.GREEN
    handler: Callable[..., Any] | None = None


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def list(self) -> list[Tool]:
        return list(self._tools.values())

    def describe_all(self) -> str:
        """Human-readable list for LLM system prompts."""
        lines = []
        for t in sorted(self._tools.values(), key=lambda x: x.name):
            lines.append(f"- {t.name}: {t.description}  [tier={t.tier.value}]")
        return "\n".join(lines) or "(no tools registered)"

    def has(self, name: str) -> bool:
        return name in self._tools


registry = ToolRegistry()
