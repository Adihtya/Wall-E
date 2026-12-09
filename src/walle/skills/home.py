"""Home skill — Step 25.

Home Assistant REST toggles + built-in simulator (demo works without hardware).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import httpx

from walle.config import get_settings


def toggle(entity_id: str, state: str = "toggle") -> str:
    """Toggle a Home Assistant entity (yellow tier: act + notify)."""
    settings = get_settings()
    if not settings.ha_url:
        # simulator mode
        return f"[simulator] {entity_id} → {state}"
    try:
        resp = httpx.post(
            f"{settings.ha_url.rstrip('/')}/api/services/homeassistant/{state}",
            headers={"Authorization": f"Bearer {settings.ha_token.get_secret_value() if settings.ha_token else ''}"},
            json={"entity_id": entity_id},
            timeout=10,
        )
        resp.raise_for_status()
        return f"{entity_id} → {state} (ok)"
    except Exception as exc:  # pragma: no cover - network dependent
        return f"{entity_id} → failed: {exc}"


def lights_on(room: str = "living room") -> str:
    return toggle(f"light.{room.replace(' ', '_')}", "turn_on")


def lights_off(room: str = "living room") -> str:
    return toggle(f"light.{room.replace(' ', '_')}", "turn_off")
