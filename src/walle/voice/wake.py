"""Push-to-talk + wake word (Step 21).

Push-to-talk is the primary v1 interface. Wake word via openWakeWord is a
stub behind a disable switch — push-to-talk always works as fallback.
"""

from __future__ import annotations

import shutil


def is_push_to_talk_available() -> bool:
    """Check if we can capture audio (macOS mic permission at OS level)."""
    return shutil.which("rec") is not None or shutil.which("sox") is not None


def wake_word_available() -> bool:
    """openWakeWord stub — not bundled in v1; push-to-talk is the fallback."""
    try:
        import openwakeword  # type: ignore

        return True
    except ImportError:
        return False
