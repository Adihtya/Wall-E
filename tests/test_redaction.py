from walle.redaction import redact, redact_value


def test_redacts_openai_key():
    out = redact("key is sk-proj-abcdefgh12345678 ok")
    assert "abcdefgh" not in out
    assert "sk-…" in out


def test_redacts_github_token_and_bearer():
    out = redact("ghp_1234567890abcdef and Bearer abc.def.ghi")
    assert "1234567890abcdef" not in out
    assert "abc.def.ghi" not in out


def test_redacts_key_value_assignments():
    out = redact("WALLE_LLM_API_KEY=supersecretvalue password: hunter2")
    assert "supersecretvalue" not in out
    assert "hunter2" not in out


def test_redact_value_nested():
    data = {"a": ["token=abc123secret"], "b": {"c": "clean"}}
    out = redact_value(data)
    assert "abc123secret" not in str(out)
    assert out["b"]["c"] == "clean"
