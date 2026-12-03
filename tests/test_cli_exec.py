"""Tests for CLI exec command."""

import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from apiguard.cli import app
from apiguard.constants import EXIT_PERMISSION_DENIED, EXIT_VALIDATION_ERROR
from apiguard.models import ApiKey

runner = CliRunner()


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_access_key")
@patch("apiguard.cli.exec_command")
def test_exec_basic(
    mock_exec: MagicMock,
    mock_can_access: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test basic exec command."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_access.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "exec",
        sample_key.name,
        "--",
        "echo",
        "test",
    ])

    # exec_command is called (and would replace process, but we mock it)
    assert mock_exec.called

    # Check environment was built with correct values
    env_arg = mock_exec.call_args[0][0]
    assert "ANTHROPIC_BASE_URL" in env_arg
    assert "ANTHROPIC_API_KEY" in env_arg
    assert env_arg["ANTHROPIC_API_KEY"] == sample_key.key

    # Check command
    cmd_arg = mock_exec.call_args[0][1]
    assert cmd_arg == ["echo", "test"]


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_access_key")
@patch("apiguard.cli.exec_command")
def test_exec_with_model(
    mock_exec: MagicMock,
    mock_can_access: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test exec with model specification."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_access.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "exec",
        sample_key.name,
        "--model", "claude-sonnet-4",
        "--",
        "python", "script.py",
    ])

    env_arg = mock_exec.call_args[0][0]
    assert env_arg["ANTHROPIC_MODEL"] == "claude-sonnet-4"


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_access_key")
@patch("apiguard.cli.exec_command")
def test_exec_with_custom_harness(
    mock_exec: MagicMock,
    mock_can_access: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test exec with custom harness."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_access.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "exec",
        sample_key.name,
        "--harness", "openai",
        "--",
        "curl", "https://api.openai.com",
    ])

    env_arg = mock_exec.call_args[0][0]
    assert "OPENAI_BASE_URL" in env_arg
    assert "OPENAI_API_KEY" in env_arg


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_access_key")
@patch("apiguard.cli.exec_command")
def test_exec_with_set_vars(
    mock_exec: MagicMock,
    mock_can_access: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test exec with custom variables via --set."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_access.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "exec",
        sample_key.name,
        "--set", "MY_TOKEN=key",
        "--set", "API_URL=endpoint",
        "--",
        "./script.sh",
    ])

    env_arg = mock_exec.call_args[0][0]
    assert env_arg["MY_TOKEN"] == sample_key.key
    assert "API_URL" in env_arg


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_access_key")
def test_exec_permission_denied(
    mock_can_access: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test exec without permission."""
    mock_get_user.return_value = "unauthorized"
    mock_check_group.return_value = None
    mock_can_access.return_value = False

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "exec",
        sample_key.name,
        "--",
        "echo", "test",
    ])

    assert result.exit_code == EXIT_PERMISSION_DENIED
    assert "Permission denied" in result.stdout


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_access_key")
def test_exec_no_command(
    mock_can_access: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test exec without command."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_access.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "exec",
        sample_key.name,
        ])

    assert result.exit_code == EXIT_VALIDATION_ERROR
    assert "No command specified" in result.stdout


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_access_key")
def test_exec_invalid_set_format(
    mock_can_access: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test exec with invalid --set format."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None
    mock_can_access.return_value = True

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "exec",
        sample_key.name,
        "--set", "INVALID_NO_EQUALS",
        "--",
        "echo", "test",
    ])

    assert result.exit_code == EXIT_VALIDATION_ERROR
    assert "Invalid --set format" in result.stdout
