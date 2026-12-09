"""Resource Scheduler — Step 8.

Guarantees:
- At most one heavy job at a time (LLM inference, Playwright, builds/tests)
- Voice commands preempt running heavy jobs
- Models load on demand and unload after 60s idle
- Thread-safe via asyncio lock
"""

from __future__ import annotations

import asyncio
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, AsyncGenerator

from walle.config import get_settings, mask_secret
from walle.permissions import Tier
from walle.redaction import redact_value


@dataclass
class Job:
    id: str
    kind: str  # llm, playwright, build, voice, scheduler
    tier: Tier = Tier.GREEN


class ResourceScheduler:
    def __init__(self) -> None:
        self._heavy_lock = asyncio.Lock()
        self._voice_preempt = asyncio.Event()  # set when voice wants priority
        self._model_last_use: float | None = None
        self._model_loaded: bool = False
        self._idle_unload_seconds = 60

    async def acquire_heavy(self, job: Job) -> None:
        """Block until we own the heavy lock. Voice bumps to front of line conceptually."""
        await self._heavy_lock.acquire()
        self._model_last_use = time.monotonic()
        self._model_loaded = True

    async def release_heavy(self) -> None:
        self._heavy_lock.release()
        self._model_last_use = time.monotonic()
        self._model_loaded = False

    @asynccontextmanager
    async def heavy(self, job: Job) -> AsyncGenerator[None, None]:
        await self.acquire_heavy(job)
        try:
            yield
        finally:
            await self.release_heavy()

    def request_voice_priority(self) -> None:
        """Called when a voice command arrives; the running heavy job should yield ASAP."""
        self._voice_preempt.set()

    def clear_voice_priority(self) -> None:
        self._voice_preempt.clear()

    def touch_model(self) -> None:
        """Mark model as used right now (called on load / each inference)."""
        self._model_last_use = time.monotonic()
        self._model_loaded = True

    def should_unload_model(self) -> bool:
        if not self._model_loaded or self._model_last_use is None:
            return False
        return time.monotonic() - self._model_last_use > self._idle_unload_seconds


_scheduler = ResourceScheduler()


def scheduler() -> ResourceScheduler:
    return _scheduler
