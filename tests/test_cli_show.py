"""Tests for CLI show command."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from apiguard.cli import app
from apiguard.constants import EXIT_NOT_FOUND, EXIT_PERMISSION_DENIED
from apiguard.models import ApiKey

runner = CliRunner()


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_access_key")
def test_show_key_table(
    mock_can_access: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test showing key details in table format."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_access.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "show",
        sample_key.name,
        ])

    assert result.exit_code == 0
    assert sample_key.name in result.stdout
    assert "anthropic" in result.stdout
    assert "sk-…" in result.stdout  # Masked key


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_access_key")
def test_show_key_json(
    mock_can_access: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test showing key details in JSON format."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_access.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "show",
        sample_key.name,
        "--format", "json",
        ])

    assert result.exit_code == 0

    import json
    data = json.loads(result.stdout)
    assert data["name"] == sample_key.name
    assert data["endpoint"] == sample_key.endpoint
    assert "path" in data


@patch("apiguard.cli.check_group_membership")
def test_show_key_not_found(
    mock_check_group: MagicMock,
    temp_store: Path,
) -> None:
    """Test showing non-existent key."""
    mock_check_group.return_value = None

    result = runner.invoke(app, ["--store", str(temp_store), "show",
        "nonexistent",
        ])

    assert result.exit_code == EXIT_NOT_FOUND
    assert "not found" in result.stdout


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_access_key")
def test_show_key_permission_denied(
    mock_can_access: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test showing key without permission."""
    mock_get_user.return_value = "unauthorized"
    mock_check_group.return_value = None
    mock_can_access.return_value = False

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "show",
        sample_key.name,
        ])

    assert result.exit_code == EXIT_PERMISSION_DENIED
    assert "Permission denied" in result.stdout
