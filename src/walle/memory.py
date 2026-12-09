"""SQLite memory layer (Step 5).

Tables: sessions, claims, verdicts, audit_actions, teachback_items,
memories, events. Evidence is stored as artifact paths, not blobs,
so the DB stays small on a 16GB Air.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from walle.config import get_walle_home

SCHEMA_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    started_at TEXT NOT NULL,
    ended_at TEXT,
    trigger TEXT NOT NULL DEFAULT 'cli',
    repo_path TEXT,
    baseline_sha TEXT,
    head_sha TEXT,
    status TEXT NOT NULL DEFAULT 'running',
    summary TEXT
);

CREATE TABLE IF NOT EXISTS claims (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    claim_text TEXT NOT NULL,
    claim_type TEXT,
    verdict TEXT NOT NULL DEFAULT 'unverified'
        CHECK (verdict IN ('pass', 'fail', 'unverified')),
    evidence_ref TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS verdicts (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL UNIQUE REFERENCES sessions(id) ON DELETE CASCADE,
    overall TEXT NOT NULL CHECK (overall IN ('PASS', 'PASS_WITH_GAPS', 'FAIL')),
    risk_level TEXT,
    report_path TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_actions (
    id TEXT PRIMARY KEY,
    ts TEXT NOT NULL,
    actor TEXT NOT NULL,
    tool TEXT,
    permission_tier TEXT,
    args_redacted_json TEXT,
    result TEXT,
    confirmed_by_user INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS teachback_items (
    id TEXT PRIMARY KEY,
    session_id TEXT REFERENCES sessions(id) ON DELETE CASCADE,
    concept TEXT NOT NULL,
    file_path TEXT,
    question TEXT NOT NULL,
    user_answer TEXT,
    grade REAL,
    misconceptions_json TEXT,
    due_at TEXT,
    mastered_at TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS memories (
    id TEXT PRIMARY KEY,
    key TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL DEFAULT 'fact',
    value TEXT NOT NULL,
    confidence REAL,
    source TEXT,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL,
    payload_json TEXT,
    source TEXT,
    processed_at TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_claims_session ON claims(session_id);
CREATE INDEX IF NOT EXISTS idx_teachback_due ON teachback_items(due_at)
    WHERE mastered_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_events_queue ON events(processed_at, created_at);
CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_actions(ts DESC);
"""

EXPECTED_TABLES = {
    "sessions",
    "claims",
    "verdicts",
    "audit_actions",
    "teachback_items",
    "memories",
    "events",
}


def default_db_path() -> Path:
    return get_walle_home() / "wall-e.db"


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or default_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db(db_path: Path | None = None) -> Path:
    """Create/migrate the database. Idempotent."""
    path = db_path or default_db_path()
    conn = connect(path)
    try:
        conn.executescript(SCHEMA)
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version < SCHEMA_VERSION:
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        conn.commit()
    finally:
        conn.close()
    return path


def list_tables(db_path: Path | None = None) -> set[str]:
    conn = connect(db_path)
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        return {r[0] for r in rows}
    finally:
        conn.close()
