"""Watcher A — file watcher: diff settles → auto-run Verify (Step 26)."""

from __future__ import annotations

import asyncio
import subprocess
import time
from pathlib import Path

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from walle.config import ensure_walle_home
from walle.git_snapshot import snapshot, detect_new_deps
from walle.claim_extractor import extract_claims
from walle.test_runner import run_tests
from walle.audit import audit_diff
from walle.report import generate_report
from walle.teachback import generate_questions, write_understanding


class DiffSettledHandler(FileSystemEventHandler):
    """Watches a repo; when the working tree settles (no changes for N seconds),
    triggers wall-e verify automatically."""

    def __init__(self, repo_path: Path, cooldown: float = 30.0) -> None:
        self.repo_path = Path(repo_path).resolve()
        self.cooldown = cooldown
        self._last_change: float | None = None
        self._task: asyncio.Task | None = None
        self._loop: asyncio.AbstractEventLoop | None = None

    def on_any_event(self, event) -> None:  # type: ignore[override]
        if event.is_directory:
            return
        # Ignore our own artifact/DB noise
        if ".db" in event.src_path or "artifacts" in event.src_path:
            return
        self._last_change = time.monotonic()
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._wait_and_verify())

    async def _wait_and_verify(self) -> None:
        while True:
            await asyncio.sleep(1)
            if self._last_change is None:
                continue
            if time.monotonic() - self._last_change >= self.cooldown:
                self._last_change = None
                await self._run_verify()
                break

    async def _run_verify(self) -> None:
        from walle.cli import verify as verify_cmd

        try:
            snap = snapshot(self.repo_path)
            snap.new_deps = detect_new_deps(snap)
            claims = extract_claims(snap.diff_text or "agent made changes")
            results = run_tests(self.repo_path)
            for c in claims:
                if c.claim_type == "test" and any(tr.passed for tr in results):
                    c.verified = True
                    c.evidence_ref = "test run passed"
            findings = audit_diff(snap, claims)
            overall = "PASS" if all(tr.passed for tr in results) and not any(f.severity == "critical" for f in findings) else "FAIL"
            risk_level = "high" if any(f.severity == "critical" for f in findings) else ("medium" if findings else "low")
            generate_report(snap, claims, results, findings, overall, risk_level)
            tb_items = generate_questions(snap.changed_files + snap.added_files)
            write_understanding(tb_items)
            print(f"[watcher] auto-verify complete: {overall} (risk: {risk_level})")
        except Exception as exc:  # pragma: no cover - watcher must not crash
            print(f"[watcher] verify failed: {exc}")


def start_watcher(repo_path: Path) -> Observer:
    observer = Observer()
    handler = DiffSettledHandler(repo_path)
    observer.schedule(handler, str(repo_path), recursive=True)
    observer.start()
    return observer


async def run_watcher(repo_path: Path) -> None:
    """Run the watcher in the current async context (used by daemon watchers)."""
    observer = start_watcher(repo_path)
    try:
        while True:
            await asyncio.sleep(60)
    except asyncio.CancelledError:
        observer.stop()
        observer.join()
