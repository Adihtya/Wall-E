import sqlite3

import pytest

from walle.memory import EXPECTED_TABLES, connect, init_db, list_tables


def test_init_creates_schema(tmp_path):
    db = tmp_path / "wall-e.db"
    init_db(db)
    assert EXPECTED_TABLES.issubset(list_tables(db))
    # Idempotent: second init is a no-op
    init_db(db)
    assert EXPECTED_TABLES.issubset(list_tables(db))


def test_insert_session_claim_verdict_audit(tmp_path):
    db = tmp_path / "wall-e.db"
    init_db(db)
    conn = connect(db)
    conn.execute(
        "INSERT INTO sessions (id, started_at, trigger) VALUES ('s1', '2026-01-01T00:00:00Z', 'cli')"
    )
    conn.execute(
        "INSERT INTO claims (id, session_id, claim_text, verdict, created_at) "
        "VALUES ('c1', 's1', 'tests pass', 'unverified', '2026-01-01T00:00:00Z')"
    )
    conn.execute(
        "INSERT INTO verdicts (id, session_id, overall, created_at) "
        "VALUES ('v1', 's1', 'PASS_WITH_GAPS', '2026-01-01T00:00:01Z')"
    )
    conn.execute(
        "INSERT INTO audit_actions (id, ts, actor, tool, permission_tier) "
        "VALUES ('a1', '2026-01-01T00:00:00Z', 'test', 'verify', 'green')"
    )
    conn.commit()
    conn.close()


def test_foreign_key_enforced(tmp_path):
    db = tmp_path / "wall-e.db"
    init_db(db)
    conn = connect(db)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO claims (id, session_id, claim_text, created_at) "
            "VALUES ('bad', 'missing-session', 'x', '2026-01-01T00:00:00Z')"
        )
    conn.close()
