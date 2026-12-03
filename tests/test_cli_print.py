"""Tests for CLI print command."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from apiguard.cli import app
from apiguard.constants import EXIT_PERMISSION_DENIED
from apiguard.models import ApiKey

runner = CliRunner()


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_print_key_as_admin(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test printing key value as admin."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_admin.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "print",
        sample_key.name,
        ])

    assert result.exit_code == 0
    # Should output the actual key, not masked
    assert sample_key.key in result.stdout
    assert sample_key.key + "\n" == result.stdout


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_print_key_no_newline(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test printing key without newline."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_admin.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "print",
        sample_key.name,
        "--no-newline",
        ])

    assert result.exit_code == 0
    assert result.stdout == sample_key.key  # No newline


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_print_key_permission_denied(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test printing key without admin permission."""
    mock_get_user.return_value = "unauthorized"
    mock_check_group.return_value = None
    mock_can_admin.return_value = False

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "print",
        sample_key.name,
        ])

    assert result.exit_code == EXIT_PERMISSION_DENIED
    assert "Permission denied" in result.stdout
    # Key value should NOT be in output
    assert sample_key.key not in result.stdout
