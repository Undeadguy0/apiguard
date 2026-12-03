"""Tests for CLI list command."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from apiguard.cli import app
from apiguard.models import ApiKey

runner = CliRunner()


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
def test_list_empty_store(
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
) -> None:
    """Test listing keys in empty store."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    result = runner.invoke(app, ["--store", str(temp_store), "list",
        ])

    assert result.exit_code == 0
    assert "No keys found" in result.stdout


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
def test_list_keys_table(
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test listing keys in table format."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    # Create a key
    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "list",
        ])

    assert result.exit_code == 0
    assert "test_key" in result.stdout
    assert "anthropic" in result.stdout
    assert "sk-…" in result.stdout  # Masked key


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
def test_list_keys_json(
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
    sample_key: ApiKey,
) -> None:
    """Test listing keys in JSON format."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    key_file = temp_store / f"{sample_key.name}.apikey"
    key_file.write_text(sample_key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "list",
        "--format", "json",
        ])

    assert result.exit_code == 0
    assert '"name": "test_key"' in result.stdout
    assert '"endpoint": "anthropic"' in result.stdout

    # Verify it's valid JSON
    import json
    data = json.loads(result.stdout)
    assert len(data) == 1
    assert data[0]["name"] == "test_key"


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
def test_list_keys_names(
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
) -> None:
    """Test listing keys in names-only format."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    # Create multiple keys
    for name in ["key1", "key2", "key3"]:
        key = ApiKey(
            name=name,
            key="sk-test",
            endpoint="anthropic",
            tags=[],
            admins=["testuser"],
            users=None,
        )
        (temp_store / f"{name}.apikey").write_text(key.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "list",
        "--format", "names",
        ])

    assert result.exit_code == 0
    lines = result.stdout.strip().split("\n")
    assert "key1" in lines
    assert "key2" in lines
    assert "key3" in lines


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
def test_list_filter_by_tag(
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
) -> None:
    """Test filtering keys by tag."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    # Create keys with different tags
    key1 = ApiKey(
        name="prod_key",
        key="sk-test",
        endpoint="anthropic",
        tags=["prod", "critical"],
        admins=["testuser"],
        users=None,
    )
    key2 = ApiKey(
        name="dev_key",
        key="sk-test",
        endpoint="anthropic",
        tags=["dev"],
        admins=["testuser"],
        users=None,
    )

    (temp_store / "prod_key.apikey").write_text(key1.to_toml())
    (temp_store / "dev_key.apikey").write_text(key2.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "list",
        "--tag", "prod",
        "--format", "names",
        ])

    assert result.exit_code == 0
    assert "prod_key" in result.stdout
    assert "dev_key" not in result.stdout


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
def test_list_filter_by_provider(
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
) -> None:
    """Test filtering keys by provider preset."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    # Create keys with different providers
    key1 = ApiKey(
        name="anthropic_key",
        key="sk-test",
        endpoint="anthropic",
        tags=[],
        admins=["testuser"],
        users=None,
    )
    key2 = ApiKey(
        name="openai_key",
        key="sk-test",
        endpoint="openai",
        tags=[],
        admins=["testuser"],
        users=None,
    )

    (temp_store / "anthropic_key.apikey").write_text(key1.to_toml())
    (temp_store / "openai_key.apikey").write_text(key2.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "list",
        "--provider", "anthropic",
        "--format", "names",
        ])

    assert result.exit_code == 0
    assert "anthropic_key" in result.stdout
    assert "openai_key" not in result.stdout


@patch("apiguard.cli.check_group_membership")
@patch("apiguard.cli.get_current_user")
@patch("apiguard.cli.can_access_key")
def test_list_hides_inaccessible_keys(
    mock_can_access: MagicMock,
    mock_get_user: MagicMock,
    mock_check_group: MagicMock,
    temp_store: Path,
) -> None:
    """Test that inaccessible keys are hidden from list."""
    mock_get_user.return_value = "testuser"
    mock_check_group.return_value = None

    # First key accessible, second not
    mock_can_access.side_effect = [True, False]

    key1 = ApiKey(
        name="accessible",
        key="sk-test",
        endpoint="anthropic",
        tags=[],
        admins=["testuser"],
        users=None,
    )
    key2 = ApiKey(
        name="forbidden",
        key="sk-test",
        endpoint="anthropic",
        tags=[],
        admins=["other_admin"],
        users=["other_user"],
    )

    (temp_store / "accessible.apikey").write_text(key1.to_toml())
    (temp_store / "forbidden.apikey").write_text(key2.to_toml())

    result = runner.invoke(app, ["--store", str(temp_store), "list",
        "--format", "names",
        ])

    assert result.exit_code == 0
    assert "accessible" in result.stdout
    assert "forbidden" not in result.stdout
