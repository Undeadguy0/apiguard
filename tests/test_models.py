"""Tests for data models."""

import pytest

from apiguard.models import ApiKey


def test_apikey_to_toml(sample_key: ApiKey) -> None:
    """Test serialization to TOML."""
    toml_str = sample_key.to_toml()

    assert 'name = "test_key"' in toml_str
    assert 'key = "sk-ant-test123456789012345678901234567890"' in toml_str
    assert 'endpoint = "anthropic"' in toml_str
    # tomli_w formats arrays with newlines, check presence instead
    assert '"test"' in toml_str
    assert '"dev"' in toml_str
    assert '"testuser"' in toml_str
    # users=None should not appear in TOML
    assert "users" not in toml_str


def test_apikey_to_toml_with_users() -> None:
    """Test serialization with explicit users list."""
    key = ApiKey(
        name="test",
        key="sk-test",
        endpoint="openai",
        tags=[],
        admins=["admin"],
        users=["user1", "user2"],
    )

    toml_str = key.to_toml()
    assert "users" in toml_str
    assert '"user1"' in toml_str
    assert '"user2"' in toml_str


def test_apikey_from_toml(sample_key: ApiKey) -> None:
    """Test deserialization from TOML."""
    toml_str = sample_key.to_toml()

    loaded_key = ApiKey.from_toml(toml_str, "test_key")

    assert loaded_key.name == sample_key.name
    assert loaded_key.key == sample_key.key
    assert loaded_key.endpoint == sample_key.endpoint
    assert loaded_key.tags == sample_key.tags
    assert loaded_key.admins == sample_key.admins
    assert loaded_key.users == sample_key.users


def test_apikey_from_toml_missing_fields() -> None:
    """Test deserialization with missing required fields."""
    incomplete_toml = """
name = "test"
endpoint = "anthropic"
"""

    with pytest.raises(ValueError, match="Missing required fields"):
        ApiKey.from_toml(incomplete_toml, "test")


def test_apikey_from_toml_invalid_toml() -> None:
    """Test deserialization with invalid TOML syntax."""
    invalid_toml = "this is not valid toml {{"

    with pytest.raises(ValueError, match="Invalid TOML"):
        ApiKey.from_toml(invalid_toml, "test")


def test_apikey_mask_key_standard() -> None:
    """Test key masking for standard format keys."""
    key = ApiKey(
        name="test",
        key="sk-ant-api03-1234567890abcdef",
        endpoint="anthropic",
        tags=[],
        admins=["admin"],
        users=None,
    )

    masked = key.mask_key()
    # mask_key_value shows prefix up to first dash + "…" + last 4 chars
    assert masked.startswith("sk-")
    assert masked.endswith("cdef")
    assert "…" in masked
    assert len(masked) < len(key.key)


def test_apikey_mask_key_short() -> None:
    """Test key masking for very short keys."""
    key = ApiKey(
        name="test",
        key="abc",
        endpoint="openai",
        tags=[],
        admins=["admin"],
        users=None,
    )

    masked = key.mask_key()
    assert masked == "…abc"


def test_apikey_mask_key_no_dash() -> None:
    """Test key masking for keys without dashes."""
    key = ApiKey(
        name="test",
        key="1234567890abcdef",
        endpoint="openai",
        tags=[],
        admins=["admin"],
        users=None,
    )

    masked = key.mask_key()
    assert masked.endswith("cdef")
    assert "…" in masked


def test_apikey_roundtrip() -> None:
    """Test full serialization/deserialization roundtrip."""
    original = ApiKey(
        name="roundtrip_test",
        key="sk-proj-1234567890abcdefghijklmnop",
        endpoint="https://api.example.com/v1",
        tags=["prod", "critical"],
        admins=["alice", "bob"],
        users=["charlie"],
    )

    # Serialize
    toml_str = original.to_toml()

    # Deserialize
    loaded = ApiKey.from_toml(toml_str, "roundtrip_test")

    # Verify all fields match
    assert loaded.name == original.name
    assert loaded.key == original.key
    assert loaded.endpoint == original.endpoint
    assert loaded.tags == original.tags
    assert loaded.admins == original.admins
    assert loaded.users == original.users
