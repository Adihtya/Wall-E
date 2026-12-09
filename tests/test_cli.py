from typer.testing import CliRunner

from walle.cli import app

runner = CliRunner()


def test_status_runs_and_redacts(tmp_path, monkeypatch):
    monkeypatch.setenv("WALLE_HOME", str(tmp_path))
    monkeypatch.setenv("WALLE_LLM_API_KEY", "sk-testsecret123456789")
    result = runner.invoke(app, ["status"])
    assert result.exit_code == 0, result.output
    assert "wall-e" in result.output
    assert "initialized" in result.output
    # Full key must never appear; only masked form
    assert "sk-testsecret123456789" not in result.output
    assert "6789" in result.output
