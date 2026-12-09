"""Test runner — Step 17.

Auto-detects test/build commands from common manifest files, runs them with
timeouts and a sanitized env, saves logs + exit codes to artifacts.
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from walle.config import ensure_walle_home
from walle.redaction import redact


@dataclass
class TestResult:
    command: str
    exit_code: int | None
    duration_seconds: float
    stdout: str
    stderr: str
    passed: bool
    artifact_path: Path | None = None


# Command candidates per manifest file
_DETECTION: list[tuple[str, list[str]]] = [
    ("package.json", ["npm test", "yarn test", "pnpm test"]),
    ("requirements.txt", ["pytest", "python -m pytest"]),
    ("pyproject.toml", ["pytest", "python -m pytest"]),
    ("Cargo.toml", ["cargo test"]),
    ("go.mod", ["go test ./..."]),
    ("Gemfile", ["bundle exec rspec"]),
]


def _detect_commands(repo_path: Path) -> list[str]:
    found: list[str] = []
    for manifest, candidates in _DETECTION:
        if (repo_path / manifest).exists():
            found.extend(candidates)
    return found or ["echo 'no test runner detected'"]


def _save_artifact(repo_path: Path, command: str, stdout: str, stderr: str, exit_code: int) -> Path:
    home = ensure_walle_home()
    artifacts = home / "artifacts"
    artifacts.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%d-%H%M%S")
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in command)[:40]
    path = artifacts / f"test-{ts}-{safe}.log"
    path.write_text(
        f"command: {command}\n"
        f"exit_code: {exit_code}\n"
        f"stdout:\n{stdout}\n"
        f"stderr:\n{stderr}\n"
    )
    return path


def run_command(command: str, repo_path: Path, timeout: int = 300) -> TestResult:
    """Run one shell command in the repo with a sanitized env."""
    env = os.environ.copy()
    # Sanitize: only keep a minimal, safe env
    safe_keys = {"PATH", "HOME", "USER", "LANG", "LC_ALL", "TMPDIR"}
    env = {k: v for k, v in env.items() if k in safe_keys}
    env["PYTHONUNBUFFERED"] = "1"

    start = time.monotonic()
    try:
        proc = subprocess.run(
            shlex.split(command),
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
        exit_code = proc.returncode
        stdout = proc.stdout
        stderr = proc.stderr
    except subprocess.TimeoutExpired as exc:
        exit_code = -1
        stdout = exc.stdout.decode() if exc.stdout else ""
        stderr = exc.stderr.decode() if exc.stderr else f"timed out after {timeout}s"
    duration = time.monotonic() - start

    passed = exit_code == 0
    artifact_path = _save_artifact(repo_path, command, stdout, stderr, exit_code)

    return TestResult(
        command=command,
        exit_code=exit_code,
        duration_seconds=round(duration, 2),
        stdout=redact(stdout),
        stderr=redact(stderr),
        passed=passed,
        artifact_path=artifact_path,
    )


def run_tests(repo_path: Path, commands: list[str] | None = None, timeout: int = 300) -> list[TestResult]:
    """Run detected (or supplied) test commands, return all results."""
    cmds = commands or _detect_commands(repo_path)
    results: list[TestResult] = []
    for cmd in cmds:
        results.append(run_command(cmd, repo_path, timeout=timeout))
    return results
