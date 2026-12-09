"""wall-e daemon (localhost FastAPI app).

Full routes land in Phase 2 (Step 10); this factory exists so the
package imports cleanly from day one.
"""

from __future__ import annotations

from fastapi import FastAPI

from walle import __version__


def create_app() -> FastAPI:
    app = FastAPI(title="wall-e", version=__version__)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    return app


app = create_app()
