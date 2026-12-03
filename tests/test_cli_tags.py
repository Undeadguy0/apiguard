"""Tests for CLI tags command."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from apiguard.cli import app
from apiguard.models import ApiKey

runner = CliRunner()


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
def test_tags_empty_store(
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
) -> None:
    """Test tags command with empty store."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    result = runner.invoke(app, ["--store", str(temp_store), "tags",
        ])

    assert result.exit_code == 0
    assert "No tags found" in result.stdout


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
def test_tags_list_with_counts(
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
) -> None:
    """Test listing tags with their usage counts."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    # Create keys with various tags
    key1 = ApiKey(
        name="key1",
        key="sk-test1",
        endpoint="anthropic",
        tags=["prod", "critical"],
        admins=["testuser"],
        users=None,
    )
    key2 = ApiKey(
        name="key2",
        key="sk-test2",
        endpoint="openai",
        tags=["prod", "dev"],
        admins=["testuser"],
        users=None,
    )
    key3 = ApiKey(
        name="key3",
        key="sk-test3",
        endpoint="anthropic",
        tags=["dev"],
        admins=["testuser"],
        users=None,
    )

    (temp_store / "key1.apikey").write_text(key1.to_toml())
    (temp_store / "key2.apikey").write_text(key2.to_toml())
    (temp_store / "key3.apikey").write_text(key3.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "tags",
        ])

    assert result.exit_code == 0
    assert "prod" in result.stdout
    assert "dev" in result.stdout
    assert "critical" in result.stdout
    # Check counts (prod=2, dev=2, critical=1)
    assert "2" in result.stdout


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_access_key")
def test_tags_respects_permissions(
    mock_can_access: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
) -> None:
    """Test that tags only count accessible keys."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    # First key accessible, second not
    mock_can_access.side_effect = [True, False]

    key1 = ApiKey(
        name="accessible",
        key="sk-test",
        endpoint="anthropic",
        tags=["visible"],
        admins=["testuser"],
        users=None,
    )
    key2 = ApiKey(
        name="forbidden",
        key="sk-test",
        endpoint="anthropic",
        tags=["hidden"],
        admins=["other_admin"],
        users=["other_user"],
    )

    (temp_store / "accessible.apikey").write_text(key1.to_toml())
    (temp_store / "forbidden.apikey").write_text(key2.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "tags",
        ])

    assert result.exit_code == 0
    assert "visible" in result.stdout
    assert "hidden" not in result.stdout
