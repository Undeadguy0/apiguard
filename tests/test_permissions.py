"""Tests for permission checking."""

import os

import pytest

from apiguard.constants import EXIT_PERMISSION_DENIED
from apiguard.models import ApiKey
from apiguard.permissions import (
    can_access_key,
    can_admin_key,
    check_group_membership,
    get_current_user,
    is_member_of_group,
    is_root,
)


def test_get_current_user(mock_user: str) -> None:
    """Test getting current user."""
    user = get_current_user()
    assert user == "testuser"


def test_is_root_false(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test is_root returns False for non-root."""
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    assert not is_root()


def test_is_root_true(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test is_root returns True for root."""
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    assert is_root()


def test_is_member_of_group_true(mock_user: str, mock_group: str) -> None:
    """Test checking membership in group."""
    assert is_member_of_group(mock_user, mock_group)


def test_is_member_of_group_false(mock_user: str, mock_group: str) -> None:
    """Test checking non-membership."""
    assert not is_member_of_group("otheruser", mock_group)


def test_is_member_of_group_nonexistent_user(mock_group: str) -> None:
    """Test checking membership for non-existent user."""
    assert not is_member_of_group("nonexistent", mock_group)


def test_is_member_of_group_nonexistent_group(mock_user: str) -> None:
    """Test checking membership in non-existent group."""
    assert not is_member_of_group(mock_user, "nonexistent_group")


def test_can_access_key_as_admin(mock_user: str, mock_group: str) -> None:
    """Test admin can access key."""
    key = ApiKey(
        name="test",
        key="sk-test",
        endpoint="anthropic",
        tags=[],
        admins=[mock_user],
        users=None,
    )

    assert can_access_key(key, mock_user, mock_group)


def test_can_access_key_as_root(mock_group: str) -> None:
    """Test root can access any key."""
    key = ApiKey(
        name="test",
        key="sk-test",
        endpoint="anthropic",
        tags=[],
        admins=["someone_else"],
        users=["specific_user"],
    )

    assert can_access_key(key, "root", mock_group)


def test_can_access_key_users_none(mock_user: str, mock_group: str) -> None:
    """Test any group member can access when users=None."""
    key = ApiKey(
        name="test",
        key="sk-test",
        endpoint="anthropic",
        tags=[],
        admins=["other_admin"],
        users=None,
    )

    assert can_access_key(key, mock_user, mock_group)


def test_can_access_key_in_users_list(mock_user: str, mock_group: str) -> None:
    """Test user in explicit users list can access."""
    key = ApiKey(
        name="test",
        key="sk-test",
        endpoint="anthropic",
        tags=[],
        admins=["other_admin"],
        users=[mock_user, "other_user"],
    )

    assert can_access_key(key, mock_user, mock_group)


def test_can_access_key_not_in_users_list(mock_group: str) -> None:
    """Test user not in explicit users list cannot access."""
    key = ApiKey(
        name="test",
        key="sk-test",
        endpoint="anthropic",
        tags=[],
        admins=["admin"],
        users=["other_user"],
    )

    assert not can_access_key(key, "unauthorized_user", mock_group)


def test_can_admin_key_as_admin(mock_user: str) -> None:
    """Test admin can administer key."""
    key = ApiKey(
        name="test",
        key="sk-test",
        endpoint="anthropic",
        tags=[],
        admins=[mock_user],
        users=None,
    )

    assert can_admin_key(key, mock_user)


def test_can_admin_key_as_root() -> None:
    """Test root can administer any key."""
    key = ApiKey(
        name="test",
        key="sk-test",
        endpoint="anthropic",
        tags=[],
        admins=["someone_else"],
        users=None,
    )

    assert can_admin_key(key, "root")


def test_can_admin_key_not_admin(mock_user: str) -> None:
    """Test non-admin cannot administer key."""
    key = ApiKey(
        name="test",
        key="sk-test",
        endpoint="anthropic",
        tags=[],
        admins=["other_admin"],
        users=[mock_user],
    )

    assert not can_admin_key(key, mock_user)


def test_check_group_membership_success(mock_user: str, mock_group: str) -> None:
    """Test successful group membership check."""
    check_group_membership(mock_group)  # Should not raise


def test_check_group_membership_as_root(
    monkeypatch: pytest.MonkeyPatch,
    mock_group: str,
) -> None:
    """Test root bypasses group membership check."""
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    check_group_membership(mock_group)  # Should not raise


def test_check_group_membership_failure(mock_user: str) -> None:
    """Test failed group membership check."""
    with pytest.raises(SystemExit) as exc_info:
        check_group_membership("nonexistent_group")

    assert exc_info.value.code == EXIT_PERMISSION_DENIED


def test_multiple_admins_access(mock_user: str, mock_group: str) -> None:
    """Test multiple admins can access key."""
    key = ApiKey(
        name="test",
        key="sk-test",
        endpoint="anthropic",
        tags=[],
        admins=["admin1", mock_user, "admin3"],
        users=None,
    )

    assert can_admin_key(key, mock_user)
    assert can_admin_key(key, "admin1")
    assert can_admin_key(key, "admin3")
    assert not can_admin_key(key, "not_an_admin")


def test_empty_users_list_vs_none(mock_user: str, mock_group: str) -> None:
    """Test difference between users=[] and users=None."""
    # users=None means all group members
    key_none = ApiKey(
        name="test1",
        key="sk-test",
        endpoint="anthropic",
        tags=[],
        admins=["admin"],
        users=None,
    )

    # users=[] means no users (only admins)
    key_empty = ApiKey(
        name="test2",
        key="sk-test",
        endpoint="anthropic",
        tags=[],
        admins=["admin"],
        users=[],
    )

    # Group member can access with users=None
    assert can_access_key(key_none, mock_user, mock_group)

    # But not with users=[]
    assert not can_access_key(key_empty, mock_user, mock_group)
