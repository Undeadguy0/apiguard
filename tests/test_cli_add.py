"""Tests for CLI add command."""

import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from apiguard.cli import app
from apiguard.constants import (
    EXIT_ALREADY_EXISTS,
    EXIT_PERMISSION_DENIED,
    EXIT_VALIDATION_ERROR,
)
from apiguard.models import ApiKey

runner = CliRunner()


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
def test_add_key_interactive(
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
) -> None:
    """Test adding a key with interactive input."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    with patch("apiguard.cli.read_key_from_input") as mock_read_key:
        mock_read_key.return_value = "sk-ant-test123456"

        result = runner.invoke(app, ["--store", str(temp_store), "add", "my_key", "--endpoint", "anthropic", ])

    assert result.exit_code == 0
    assert "Added key 'my_key'" in result.stdout

    # Verify key file was created
    key_file = temp_store / "my_key.apikey"
    assert key_file.exists()

    # Verify permissions
    assert key_file.stat().st_mode & 0o777 == 0o660


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
def test_add_key_from_stdin(
    mock_get_user: MagicMock, mock_check_group: MagicMock, temp_store: Path, ) -> None:
    """Test adding a key from stdin."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    result = runner.invoke(app, ["--store", str(temp_store), "add", "stdin_key", "--endpoint", "openai", "--key-stdin", ], input="sk-proj-test123456\n")

    assert result.exit_code == 0
    assert "Added key 'stdin_key'" in result.stdout


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
def test_add_key_from_env(
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test adding a key from environment variable."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    monkeypatch.setenv("MY_API_KEY", "sk-test-from-env")

    result = runner.invoke(app, ["--store", str(temp_store), "add", "env_key", "--endpoint", "anthropic", "--key-env", "MY_API_KEY", ])

    assert result.exit_code == 0
    assert "Added key 'env_key'" in result.stdout


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
def test_add_key_with_tags(
    mock_get_user: MagicMock, mock_check_group: MagicMock, temp_store: Path, ) -> None:
    """Test adding a key with tags."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    result = runner.invoke(app, ["--store", str(temp_store), "add", "tagged_key", "--endpoint", "anthropic", "--tag", "prod", "--tag", "critical", "--key-stdin", ], input="sk-ant-test\n")

    assert result.exit_code == 0

    # Verify tags in file
    key_file = temp_store / "tagged_key.apikey"
    content = key_file.read_text()
    assert '"prod"' in content
    assert '"critical"' in content


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
def test_add_key_with_custom_admins(
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
) -> None:
    """Test adding a key with custom admin list."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    result = runner.invoke(app, ["--store", str(temp_store), "add", "admin_key", "--endpoint", "anthropic", "--admin", "alice", "--admin", "bob", "--key-stdin", ], input="sk-ant-test\n")

    assert result.exit_code == 0

    key_file = temp_store / "admin_key.apikey"
    content = key_file.read_text()
    assert '"alice"' in content
    assert '"bob"' in content


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
def test_add_key_already_exists(
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
) -> None:
    """Test adding a key that already exists."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    # Add first time
    result1 = runner.invoke(app, ["--store", str(temp_store), "add", "duplicate_key", "--endpoint", "anthropic", "--key-stdin", ], input="sk-ant-test\n")
    assert result1.exit_code == 0

    # Try to add again without force
    result2 = runner.invoke(app, ["--store", str(temp_store), "add", "duplicate_key", "--endpoint", "anthropic", "--key-stdin", ], input="sk-ant-test2\n")

    assert result2.exit_code == EXIT_ALREADY_EXISTS
    assert "already exists" in result2.stdout


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
def test_add_key_force_overwrite_preserves_metadata(
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    mock_user: str,
) -> None:
    """Force overwrite replaces key/endpoint but preserves existing metadata."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    # First add with a co-owner and a tag
    result1 = runner.invoke(app, [
        "--store", str(temp_store), "add", "force_key",
        "--endpoint", "anthropic",
        "--admin", "testuser", "--admin", "alice",
        "--tag", "prod",
        "--key-stdin",
    ], input="sk-ant-old\n")
    assert result1.exit_code == 0

    # Overwrite with force, no --admin/--tag
    result2 = runner.invoke(app, [
        "--store", str(temp_store), "add", "force_key",
        "--endpoint", "openai", "--key-stdin", "--force",
    ], input="sk-proj-new\n")
    assert result2.exit_code == 0

    key_file = temp_store / "force_key.apikey"
    content = key_file.read_text()
    assert "openai" in content
    assert "sk-proj-new" in content
    # Metadata preserved from the original key
    assert "alice" in content
    assert "prod" in content


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
def test_add_key_force_denied_for_non_admin(
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    mock_user: str,
) -> None:
    """A user who is not an admin of the existing key cannot force-overwrite it."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    # alice owns the key
    existing = ApiKey(
        name="owned_key",
        key="sk-old",
        endpoint="anthropic",
        tags=[],
        admins=["alice"],
        users=None,
    )
    (temp_store / "owned_key.apikey").write_text(existing.to_toml())

    # testuser (non-admin) tries to overwrite it
    result = runner.invoke(app, [
        "--store", str(temp_store), "add", "owned_key",
        "--endpoint", "openai", "--key-stdin", "--force",
    ], input="sk-stolen\n")

    assert result.exit_code == EXIT_PERMISSION_DENIED

    content = (temp_store / "owned_key.apikey").read_text()
    assert "sk-old" in content
    assert "openai" not in content
    assert "alice" in content


@patch("apiguard.cli.check_group_membership")
def test_add_key_invalid_name(
    mock_check_group: MagicMock,
    temp_store: Path,
) -> None:
    """Test adding a key with invalid name."""
    mock_check_group.return_value = None

    result = runner.invoke(app, ["--store", str(temp_store), "add", "Invalid-Name", # Uppercase not allowed
        "--endpoint", "anthropic", "--key-stdin", ], input="sk-ant-test\n")

    assert result.exit_code == EXIT_VALIDATION_ERROR
    assert "Invalid key name" in result.stdout


@patch("apiguard.cli.check_group_membership")
def test_add_key_invalid_endpoint(
    mock_check_group: MagicMock,
    temp_store: Path,
) -> None:
    """Test adding a key with invalid endpoint."""
    mock_check_group.return_value = None

    result = runner.invoke(app, ["--store", str(temp_store), "add", "bad_endpoint", "--endpoint", "http://insecure.com", # Must be https://
        "--key-stdin", ], input="sk-ant-test\n")

    assert result.exit_code == EXIT_VALIDATION_ERROR
    assert "Invalid endpoint" in result.stdout or "https://" in result.stdout


@patch("apiguard.cli.check_group_membership")
def test_add_key_empty_value(
    mock_check_group: MagicMock,
    temp_store: Path,
) -> None:
    """Test adding a key with empty value."""
    mock_check_group.return_value = None

    result = runner.invoke(app, ["--store", str(temp_store), "add", "empty_key", "--endpoint", "anthropic", "--key-stdin", ], input="\n")

    assert result.exit_code == EXIT_VALIDATION_ERROR
    assert "cannot be empty" in result.stdout


@patch("apiguard.cli.check_group_membership")
def test_add_key_with_whitespace(
    mock_check_group: MagicMock,
    temp_store: Path,
) -> None:
    """Test adding a key with internal whitespace."""
    mock_check_group.return_value = None

    result = runner.invoke(app, ["--store", str(temp_store), "add", "space_key", "--endpoint", "anthropic", "--key-stdin", ], input="sk-ant test\n")

    assert result.exit_code == EXIT_VALIDATION_ERROR
    assert "whitespace" in result.stdout
