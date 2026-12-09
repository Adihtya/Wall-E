"""wall-e daemon — Step 10.

FastAPI app on localhost with /health, /status, /ask.
Token-protected; daemon token generated under WALLE_HOME if unset.
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from fastapi import FastAPI, HTTPException, Header

from walle import __version__
from walle.config import ensure_walle_home, get_settings
from walle.memory import EXPECTED_TABLES, init_db, list_tables


def _resolve_token(settings) -> str:
    env_token = settings.daemon_token
    if env_token and env_token.get_secret_value():
        return env_token.get_secret_value()
    token_path = Path(ensure_walle_home()) / "token.txt"
    if token_path.exists():
        return token_path.read_text().strip()
    token = secrets.token_urlsafe(24)
    token_path.write_text(token + "\n")
    return token


def create_app() -> FastAPI:
    app = FastAPI(title="wall-e", version=__version__)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @app.get("/status")
    def status(authorization: str | None = Header(default=None)) -> dict:
        expected = _resolve_token(get_settings())
        if not authorization or authorization != f"Bearer {expected}":
            raise HTTPException(status_code=401, detail="unauthorized")
        init_db()
        tables = list_tables()
        settings = get_settings()
        return {
            "version": __version__,
            "python": "3.12",
            "database_initialized": EXPECTED_TABLES.issubset(tables),
            "whisper_model_found": settings.resolved_whisper_model().exists(),
            "daemon": f"{settings.daemon_host}:{settings.daemon_port}",
            "proactive_enabled": settings.proactive_enabled,
            "wake_word_enabled": settings.wake_word_enabled,
        }

    @app.post("/ask")
    def ask(payload: dict, authorization: str | None = Header(default=None)) -> dict:
        expected = _resolve_token(get_settings())
        if not authorization or authorization != f"Bearer {expected}":
            raise HTTPException(status_code=401, detail="unauthorized")
        prompt = payload.get("prompt", "")
        if not prompt:
            raise HTTPException(status_code=400, detail="prompt required")
        # Stubbed answer — Phase 3 wires this to the LLM planner.
        return {
            "ok": True,
            "prompt": prompt,
            "answer": f"[stub] wall-e received: {prompt!r}. LLM planner wired in Phase 3.",
        }

    return app


app = create_app()
