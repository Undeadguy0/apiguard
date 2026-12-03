"""Tests for CLI edit command."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from apiguard.cli import app
from apiguard.constants import (
    EXIT_PERMISSION_DENIED,
    EXIT_VALIDATION_ERROR,
)
from apiguard.models import ApiKey

runner = CliRunner()


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_edit_add_tag(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
    mock_user: str,
) -> None:
    """Test adding tags to a key."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_admin.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "edit",
        sample_key.name,
        "--add-tag", "production",
        ])

    assert result.exit_code == 0
    assert "Updated key" in result.stdout

    # Verify tag was added
    content = key_file.read_text()
    assert '"production"' in content


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_edit_remove_tag(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
    mock_user: str,
) -> None:
    """Test removing tags from a key."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_admin.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "edit",
        sample_key.name,
        "--remove-tag", "test",
        ])

    assert result.exit_code == 0

    # Verify tag was removed
    from apiguard.storage import load_key
    key = load_key(temp_store, sample_key.name)
    assert "test" not in key.tags


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_edit_change_endpoint(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
    mock_user: str,
) -> None:
    """Test changing endpoint."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_admin.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "edit",
        sample_key.name,
        "--endpoint", "openai",
        ])

    assert result.exit_code == 0

    from apiguard.storage import load_key
    key = load_key(temp_store, sample_key.name)
    assert key.endpoint == "openai"


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_edit_add_admin(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
    mock_user: str,
) -> None:
    """Test adding admin to a key."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_admin.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "edit",
        sample_key.name,
        "--add-admin", "alice",
        ])

    assert result.exit_code == 0

    from apiguard.storage import load_key
    key = load_key(temp_store, sample_key.name)
    assert "alice" in key.admins


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_edit_cannot_remove_last_admin(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test that removing last admin is prevented."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_admin.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "edit",
        sample_key.name,
        "--remove-admin", "testuser",
        ])

    assert result.exit_code == EXIT_VALIDATION_ERROR
    assert "Cannot remove last admin" in result.stdout


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_edit_rename_key(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test renaming a key."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_admin.return_value = True

    old_file = temp_store / f"{sample_key.name}.apikey"
    old_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "edit",
        sample_key.name,
        "--rename", "new_name",
        ])

    assert result.exit_code == 0
    assert "Renamed" in result.stdout

    # Old file should not exist
    assert not old_file.exists()

    # New file should exist
    new_file = temp_store / "new_name.apikey"
    assert new_file.exists()


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_edit_permission_denied(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test editing without admin permission."""
    mock_get_user.return_value = "unauthorized"
    mock_check_group.return_value = None
    mock_can_admin.return_value = False

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "edit",
        sample_key.name,
        "--add-tag", "new_tag",
        ])

    assert result.exit_code == EXIT_PERMISSION_DENIED
    assert "Only admins" in result.stdout


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_admin_key")
def test_edit_no_options(
    mock_can_admin: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test edit with no options provided."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_admin.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "edit",
        sample_key.name,
        ])

    assert result.exit_code == EXIT_VALIDATION_ERROR
    assert "At least one edit option required" in result.stdout
