"""Tests for CLI init command."""

import os
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from apiguard.cli import app
from apiguard.constants import EXIT_PERMISSION_DENIED, EXIT_VALIDATION_ERROR

runner = CliRunner()


@patch("apiguard.cli.is_root")
@patch("apiguard.cli.subprocess.run")
@patch("apiguard.cli.grp.getgrnam")
@patch("apiguard.cli.pwd.getpwnam")
@pytest.mark.skip(reason="Requires complex subprocess mocking")
def test_init_success(
    mock_getpwnam: MagicMock,
    mock_getgrnam: MagicMock,
    mock_subprocess: MagicMock,
    mock_is_root: MagicMock,
    tmp_path: Path,
) -> None:
    """Test successful initialization."""
    mock_is_root.return_value = True
    mock_getpwnam.return_value = MagicMock(pw_name="testuser")
    mock_getgrnam.side_effect = KeyError("Group not found")  # Group doesn't exist yet
    mock_subprocess.return_value = MagicMock(returncode=0)

    store = tmp_path / "test_store"

    result = runner.invoke(app, [
        "init",
        "--store", str(store),
        "--group", "test_group",
        "--add-user", "testuser",
    ])

    assert result.exit_code == 0
    assert "Created group" in result.stdout or "already exists" in result.stdout
    assert store.exists()


@patch("apiguard.cli.is_root")
def test_init_requires_root(mock_is_root: MagicMock) -> None:
    """Test that init requires root privileges."""
    mock_is_root.return_value = False

    result = runner.invoke(app, [
        "init",
        "--add-user", "testuser",
    ])

    assert result.exit_code == EXIT_PERMISSION_DENIED
    assert "requires root" in result.stdout.lower()


@patch("apiguard.cli.is_root")
@patch("apiguard.cli.pwd.getpwnam")
def test_init_nonexistent_user(
    mock_getpwnam: MagicMock,
    mock_is_root: MagicMock,
) -> None:
    """Test init with non-existent user."""
    mock_is_root.return_value = True
    mock_getpwnam.side_effect = KeyError("User not found")

    result = runner.invoke(app, [
        "init",
        "--add-user", "nonexistent",
    ])

    assert result.exit_code == EXIT_VALIDATION_ERROR
    assert "does not exist" in result.stdout


@patch("apiguard.cli.is_root")
def test_init_no_users(mock_is_root: MagicMock) -> None:
    """Test init without any users."""
    mock_is_root.return_value = True

    result = runner.invoke(app, ["init"])

    # Typer returns exit code 2 for missing required parameter
    assert result.exit_code == 2
    assert "add-user" in result.stdout.lower() or "required" in result.stdout.lower()


@patch("apiguard.cli.is_root")
@patch("apiguard.cli.subprocess.run")
@patch("apiguard.cli.grp.getgrnam")
@patch("apiguard.cli.pwd.getpwnam")
@pytest.mark.skip(reason="Requires complex subprocess mocking")
def test_init_idempotent(
    mock_getpwnam: MagicMock,
    mock_getgrnam: MagicMock,
    mock_subprocess: MagicMock,
    mock_is_root: MagicMock,
    tmp_path: Path,
) -> None:
    """Test that init is idempotent (can run multiple times)."""
    mock_is_root.return_value = True
    mock_getpwnam.return_value = MagicMock(pw_name="testuser")

    # Group already exists
    mock_gr = MagicMock()
    mock_gr.gr_name = "test_group"
    mock_gr.gr_gid = 2000
    mock_getgrnam.return_value = mock_gr

    mock_subprocess.return_value = MagicMock(returncode=0)

    store = tmp_path / "test_store"
    store.mkdir(mode=0o770)

    result = runner.invoke(app, [
        "init",
        "--store", str(store),
        "--group", "test_group",
        "--add-user", "testuser",
    ])

    assert result.exit_code == 0
    assert "already exists" in result.stdout
