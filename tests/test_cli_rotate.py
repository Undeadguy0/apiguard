"""Tests for CLI rotate command."""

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
def test_rotate_key_from_stdin(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
    mock_user: str,
) -> None:
    """Test rotating key value from stdin."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_admin.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    new_key_value = "sk-ant-newkey123456789"

    result = runner.invoke(app, ["--store", str(temp_store), "rotate", sample_key.name, "--key-stdin", ], input=new_key_value + "\n")

    assert result.exit_code == 0
    assert "Rotated key" in result.stdout

    # Verify new key value
    from apiguard.storage import load_key
    key = load_key(temp_store, sample_key.name)
    assert key.key == new_key_value

    # Verify metadata unchanged
    assert key.endpoint == sample_key.endpoint
    assert key.tags == sample_key.tags
    assert key.admins == sample_key.admins


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_rotate_key_interactive(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
    mock_user: str,
) -> None:
    """Test rotating key with interactive input."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_admin.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    with patch("apiguard.cli.read_key_from_input") as mock_read:
        mock_read.return_value = "sk-ant-interactive-new"

        result = runner.invoke(app, ["--store", str(temp_store), "rotate", sample_key.name, ])

    assert result.exit_code == 0

    from apiguard.storage import load_key
    key = load_key(temp_store, sample_key.name)
    assert key.key == "sk-ant-interactive-new"


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_rotate_key_permission_denied(
    mock_can_admin: MagicMock, mock_get_user: MagicMock, mock_check_group: MagicMock, temp_store: Path, sample_key: ApiKey, ) -> None:
    """Test rotating key without admin permission."""
    mock_get_user.return_value = "unauthorized"
    mock_check_group.return_value = None
    mock_can_admin.return_value = False

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "rotate", sample_key.name, "--key-stdin", ], input="sk-new-key\n")

    assert result.exit_code == EXIT_PERMISSION_DENIED
    assert "Only admins" in result.stdout
