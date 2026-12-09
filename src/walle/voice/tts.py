"""Text-to-speech via macOS `say` (Step 21)."""

from __future__ import annotations

import subprocess


def speak(text: str, voice: str | None = None, rate: int = 200) -> None:
    """Speak text aloud using macOS say. Interruptible by killing the process."""
    cmd = ["say", "-r", str(rate)]
    if voice:
        cmd.extend(["-v", voice])
    cmd.append(text)
    subprocess.run(cmd, check=False)
