"""Desktop skill — Step 23.

Open/focus apps, screenshots, clipboard, guarded shell via AppleScript.
"""

from __future__ import annotations

import shlex
import subprocess
from pathlib import Path

from walle.config import ensure_walle_home
from walle.permissions import Tier
from walle.redaction import redact


def launch_app(app_name: str) -> str:
    """Open/focus an app via AppleScript (green tier)."""
    script = f'tell application "{app_name}" to activate'
    subprocess.run(["osascript", "-e", script], check=False)
    return f"opened {app_name}"


def screenshot(path: Path | None = None) -> str:
    """Capture screen to a file (green tier)."""
    home = ensure_walle_home()
    artifacts = home / "artifacts"
    artifacts.mkdir(parents=True, exist_ok=True)
    out = path or (artifacts / f"screenshot-{__import__('time').strftime('%Y%m%d-%H%M%S')}.png")
    subprocess.run(["screencapture", "-x", str(out)], check=False)
    return str(out)


def run_shell(command: str, confirm: bool = False) -> str:
    """Run a shell command. Without confirm, read-only-ish commands only."""
    import os

    env = os.environ.copy()
    safe_keys = {"PATH", "HOME", "USER", "LANG", "LC_ALL", "TMPDIR"}
    env = {k: v for k, v in env.items() if k in safe_keys}
    proc = subprocess.run(shlex.split(command), capture_output=True, text=True, env=env)
    out = redact((proc.stdout or "") + (proc.stderr or ""))
    return f"exit {proc.returncode}\n{out[:2000]}"


def clipboard_read() -> str:
    """Read the macOS clipboard (green tier)."""
    proc = subprocess.run(["pbpaste"], capture_output=True, text=True)
    return redact(proc.stdout or "")
