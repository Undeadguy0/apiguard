"""Tests for CLI providers command."""

from typer.testing import CliRunner

from apiguard.cli import app

runner = CliRunner()


def test_providers_table() -> None:
    """Test listing providers in table format."""
    result = runner.invoke(app, ["providers"])

    assert result.exit_code == 0
    assert "anthropic" in result.stdout
    assert "openai" in result.stdout
    assert "xai" in result.stdout
    assert "api.anthropic.com" in result.stdout


def test_providers_json() -> None:
    """Test listing providers in JSON format."""
    result = runner.invoke(app, ["providers", "--format", "json"])

    assert result.exit_code == 0

    # Verify valid JSON
    import json
    data = json.loads(result.stdout)

    assert isinstance(data, list)
    assert len(data) > 0

    # Check structure
    provider = data[0]
    assert "name" in provider
    assert "base_url" in provider
    assert "default_harness" in provider

    # Verify specific providers
    provider_names = [p["name"] for p in data]
    assert "anthropic" in provider_names
    assert "openai" in provider_names
