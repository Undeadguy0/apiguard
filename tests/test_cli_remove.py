"""Tests for CLI remove command."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from apiguard.cli import app
from apiguard.constants import EXIT_ERROR, EXIT_PERMISSION_DENIED, EXIT_SUCCESS, EXIT_VALIDATION_ERROR
from apiguard.models import ApiKey

runner = CliRunner()


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_remove_key_with_yes_flag(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test removing key with --yes flag."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_admin.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "remove",
        sample_key.name,
        "--yes",
        ])

    assert result.exit_code == 0
    assert "Removed key" in result.stdout
    assert not key_file.exists()


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_remove_key_non_interactive_without_yes(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test removing key in non-interactive mode without --yes fails."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_admin.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    # CliRunner doesn't emulate TTY, so this will fail
    result = runner.invoke(app, ["--store", str(temp_store), "remove",
        sample_key.name,
        ])

    assert result.exit_code == EXIT_ERROR
    assert "non-interactive" in result.stdout or "Cannot confirm" in result.stdout
    # Key should still exist
    assert key_file.exists()


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_remove_key_permission_denied(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test removing key without admin permission."""
    mock_get_user.return_value = "unauthorized"
    mock_check_group.return_value = None
    mock_can_admin.return_value = False

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "remove",
        sample_key.name,
        "--yes",
        ])

    assert result.exit_code == EXIT_PERMISSION_DENIED
    assert "Only admins" in result.stdout
    # Key should still exist
    assert key_file.exists()


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_remove_path_traversal(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    tmp_path: Path,
    sample_key: ApiKey,
) -> None:
    """remove rejects a name escaping the store and leaves the outside file intact."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_admin.return_value = True

    outside_dir = tmp_path / "outside"
    outside_dir.mkdir()
    outside_file = outside_dir / "ev.apikey"
    outside_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, [
        "--store", str(temp_store), "remove", "../outside/ev", "--yes",
    ])

    assert result.exit_code == EXIT_VALIDATION_ERROR
    assert outside_file.exists()
