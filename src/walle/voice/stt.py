"""Speech-to-text via whisper.cpp (Step 21)."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from walle.config import get_settings


def transcribe(wav_path: Path | str, model_path: Path | str | None = None) -> str:
    """Transcribe an audio file to text using whisper-cli."""
    settings = get_settings()
    model = Path(model_path or settings.resolved_whisper_model())
    if not model.exists():
        raise FileNotFoundError(f"whisper model not found: {model}")

    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as tf:
        out_path = Path(tf.name)

    try:
        result = subprocess.run(
            [
                "whisper-cli",
                "-m", str(model),
                "-f", str(wav_path),
                "-of", str(out_path),
                "-otxt",
                "--no-timestamps",
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode != 0:
            raise RuntimeError(f"whisper-cli failed: {result.stderr.strip()}")
        text = out_path.read_text(errors="ignore").strip()
        return text
    finally:
        out_path.unlink(missing_ok=True)
