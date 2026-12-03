"""Test configuration and fixtures."""

import grp
import os
import pwd
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest

from apiguard.models import ApiKey


@pytest.fixture
def temp_store(tmp_path: Path) -> Path:
    """Create a temporary store directory."""
    store = tmp_path / "apiguard"
    store.mkdir(mode=0o770)
    return store


@pytest.fixture
def mock_user(monkeypatch: pytest.MonkeyPatch) -> str:
    """Mock current user to 'testuser'."""
    username = "testuser"

    # Mock getuid
    monkeypatch.setattr(os, "getuid", lambda: 1000)
    monkeypatch.setattr(os, "geteuid", lambda: 1000)

    # Mock pwd.getpwuid
    mock_pw = MagicMock()
    mock_pw.pw_name = username
    mock_pw.pw_uid = 1000
    mock_pw.pw_gid = 1000
    monkeypatch.setattr(pwd, "getpwuid", lambda uid: mock_pw)

    # Mock pwd.getpwnam
    def mock_getpwnam(name: str) -> Any:
        if name == username:
            return mock_pw
        raise KeyError(f"User {name} not found")

    monkeypatch.setattr(pwd, "getpwnam", mock_getpwnam)

    return username


@pytest.fixture
def mock_group(monkeypatch: pytest.MonkeyPatch, mock_user: str) -> str:
    """Mock group 'key_owners' with mock_user as member."""
    group_name = "key_owners"

    # Mock grp.getgrnam
    mock_gr = MagicMock()
    mock_gr.gr_name = group_name
    mock_gr.gr_gid = 2000
    mock_gr.gr_mem = [mock_user]

    def mock_getgrnam(name: str) -> Any:
        if name == group_name:
            return mock_gr
        raise KeyError(f"Group {name} not found")

    monkeypatch.setattr(grp, "getgrnam", mock_getgrnam)

    return group_name


@pytest.fixture
def sample_key() -> ApiKey:
    """Create a sample API key for testing."""
    return ApiKey(
        name="test_key",
        key="sk-ant-test123456789012345678901234567890",
        endpoint="anthropic",
        tags=["test", "dev"],
        admins=["testuser"],
        users=None,
    )


@pytest.fixture
def sample_key_file(temp_store: Path, sample_key: ApiKey) -> Path:
    """Create a sample key file in temp store."""
    key_path = temp_store / f"{sample_key.name}.apikey"
    key_path.write_text(sample_key.to_toml())
    os.chmod(key_path, 0o660)
    return key_path
