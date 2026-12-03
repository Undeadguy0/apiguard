"""Tests for storage operations."""

import os
from pathlib import Path

import pytest

from apiguard.constants import (
    EXIT_ALREADY_EXISTS,
    EXIT_NOT_FOUND,
    EXIT_PERMISSION_DENIED,
    EXIT_VALIDATION_ERROR,
)
from apiguard.models import ApiKey
from apiguard.storage import (
    delete_key,
    ensure_store_exists,
    get_store_path,
    list_keys,
    load_key,
    save_key,
)


def test_get_store_path_with_argument() -> None:
    """Test getting store path from argument."""
    path = Path("/custom/path")
    result = get_store_path(path)
    assert result == path


def test_get_store_path_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test getting store path from environment."""
    custom_path = "/env/path"
    monkeypatch.setenv("APIGUARD_STORE", custom_path)

    result = get_store_path(None)
    assert result == Path(custom_path)


def test_get_store_path_default() -> None:
    """Test getting default store path."""
    from apiguard.constants import DEFAULT_STORE

    result = get_store_path(None)
    assert result == DEFAULT_STORE


def test_ensure_store_exists_success(temp_store: Path) -> None:
    """Test store existence check with valid store."""
    ensure_store_exists(temp_store)  # Should not raise


def test_ensure_store_exists_missing(tmp_path: Path) -> None:
    """Test store existence check with missing store."""
    missing = tmp_path / "nonexistent"

    with pytest.raises(SystemExit) as exc_info:
        ensure_store_exists(missing)

    assert exc_info.value.code == EXIT_NOT_FOUND


def test_ensure_store_exists_not_directory(tmp_path: Path) -> None:
    """Test store existence check with file instead of directory."""
    file_path = tmp_path / "file"
    file_path.touch()

    with pytest.raises(SystemExit) as exc_info:
        ensure_store_exists(file_path)

    assert exc_info.value.code == EXIT_VALIDATION_ERROR


def test_list_keys_empty(temp_store: Path) -> None:
    """Test listing keys in empty store."""
    keys = list_keys(temp_store)
    assert keys == []


def test_list_keys_with_files(temp_store: Path) -> None:
    """Test listing keys with existing key files."""
    # Create some key files
    (temp_store / "key1.apikey").touch()
    (temp_store / "key2.apikey").touch()
    (temp_store / "not_a_key.txt").touch()

    keys = list_keys(temp_store)
    assert sorted(keys) == ["key1", "key2"]


def test_save_key(temp_store: Path, sample_key: ApiKey) -> None:
    """Test saving a key."""
    save_key(temp_store, sample_key)

    key_path = temp_store / "test_key.apikey"
    assert key_path.exists()

    # Check permissions
    stat = key_path.stat()
    assert stat.st_mode & 0o777 == 0o660


def test_save_key_already_exists(temp_store: Path, sample_key: ApiKey) -> None:
    """Test saving a key that already exists without force."""
    save_key(temp_store, sample_key)

    with pytest.raises(SystemExit) as exc_info:
        save_key(temp_store, sample_key, force=False)

    assert exc_info.value.code == EXIT_ALREADY_EXISTS


def test_save_key_force_overwrite(
    temp_store: Path, sample_key: ApiKey, mock_user: str
) -> None:
    """Test force overwriting an existing key."""
    save_key(temp_store, sample_key)

    # Modify and save again with force
    sample_key.tags = ["modified"]
    save_key(temp_store, sample_key, force=True)

    # Verify it was updated
    loaded = load_key(temp_store, sample_key.name)
    assert loaded.tags == ["modified"]


def test_load_key(temp_store: Path, sample_key_file: Path, sample_key: ApiKey) -> None:
    """Test loading a key."""
    loaded = load_key(temp_store, sample_key.name)

    assert loaded.name == sample_key.name
    assert loaded.key == sample_key.key
    assert loaded.endpoint == sample_key.endpoint


def test_load_key_not_found(temp_store: Path) -> None:
    """Test loading a non-existent key."""
    with pytest.raises(SystemExit) as exc_info:
        load_key(temp_store, "nonexistent")

    assert exc_info.value.code == EXIT_NOT_FOUND


def test_load_key_invalid_toml(temp_store: Path) -> None:
    """Test loading a key with invalid TOML."""
    key_path = temp_store / "invalid.apikey"
    key_path.write_text("this is not valid toml {{")

    with pytest.raises(SystemExit) as exc_info:
        load_key(temp_store, "invalid")

    assert exc_info.value.code == EXIT_VALIDATION_ERROR


def test_delete_key(temp_store: Path, sample_key_file: Path, sample_key: ApiKey) -> None:
    """Test deleting a key."""
    assert sample_key_file.exists()

    delete_key(temp_store, sample_key.name)

    assert not sample_key_file.exists()


def test_delete_key_not_found(temp_store: Path) -> None:
    """Test deleting a non-existent key."""
    with pytest.raises(SystemExit) as exc_info:
        delete_key(temp_store, "nonexistent")

    assert exc_info.value.code == EXIT_NOT_FOUND


def test_key_file_permissions_preserved(
    temp_store: Path, sample_key: ApiKey, mock_user: str
) -> None:
    """Test that key files maintain 0660 permissions."""
    save_key(temp_store, sample_key)

    key_path = temp_store / f"{sample_key.name}.apikey"

    # Verify initial permissions
    assert key_path.stat().st_mode & 0o777 == 0o660

    # Try to change permissions externally
    os.chmod(key_path, 0o644)

    # Save again (force) and verify permissions are restored
    save_key(temp_store, sample_key, force=True)
    assert key_path.stat().st_mode & 0o777 == 0o660


def test_save_key_force_denied_for_non_admin(
    temp_store: Path, mock_user: str
) -> None:
    """A non-admin of the existing key cannot force-overwrite it."""
    existing = ApiKey(
        name="owned_by_alice",
        key="sk-old",
        endpoint="anthropic",
        tags=[],
        admins=["alice"],
        users=None,
    )
    save_key(temp_store, existing)

    replacement = ApiKey(
        name="owned_by_alice",
        key="sk-stolen",
        endpoint="openai",
        tags=[],
        admins=[mock_user],
        users=None,
    )

    with pytest.raises(SystemExit) as exc_info:
        save_key(temp_store, replacement, force=True)

    assert exc_info.value.code == EXIT_PERMISSION_DENIED

    loaded = load_key(temp_store, "owned_by_alice")
    assert loaded.key == "sk-old"
    assert loaded.admins == ["alice"]


def test_save_key_force_preserve_metadata(
    temp_store: Path, sample_key: ApiKey, mock_user: str
) -> None:
    """force + preserve_metadata keeps admins/users/tags, replaces key and endpoint."""
    sample_key.admins = ["testuser", "co-owner"]
    sample_key.users = ["worker"]
    sample_key.tags = ["keep"]
    save_key(temp_store, sample_key)

    replacement = ApiKey(
        name=sample_key.name,
        key="sk-brand-new",
        endpoint="openai",
        tags=["ignored"],
        admins=["attacker"],
        users=None,
    )

    save_key(temp_store, replacement, force=True, preserve_metadata=True)

    loaded = load_key(temp_store, sample_key.name)
    assert loaded.key == "sk-brand-new"
    assert loaded.endpoint == "openai"
    assert loaded.admins == ["testuser", "co-owner"]
    assert loaded.users == ["worker"]
    assert loaded.tags == ["keep"]


def test_load_key_rejects_path_traversal(
    temp_store: Path, tmp_path: Path, sample_key: ApiKey
) -> None:
    """A name escaping the store is rejected; the outside file is untouched."""
    outside = tmp_path / "outside.apikey"
    outside.write_text(sample_key.to_toml())

    with pytest.raises(SystemExit) as exc_info:
        load_key(temp_store, "../outside")

    assert exc_info.value.code == EXIT_VALIDATION_ERROR
    assert outside.read_text() == sample_key.to_toml()


def test_delete_key_rejects_path_traversal(temp_store: Path, tmp_path: Path) -> None:
    """delete_key refuses to delete a file outside the store."""
    outside = tmp_path / "outside.apikey"
    outside.write_text("secret")

    with pytest.raises(SystemExit) as exc_info:
        delete_key(temp_store, "../outside")

    assert exc_info.value.code == EXIT_VALIDATION_ERROR
    assert outside.exists()


def test_save_key_rejects_path_traversal(temp_store: Path, tmp_path: Path) -> None:
    """save_key refuses to write a key whose name escapes the store."""
    bad_key = ApiKey(
        name="../outside",
        key="sk-secret",
        endpoint="anthropic",
        tags=[],
        admins=["testuser"],
        users=None,
    )

    with pytest.raises(SystemExit) as exc_info:
        save_key(temp_store, bad_key)

    assert exc_info.value.code == EXIT_VALIDATION_ERROR
    assert not (tmp_path / "outside.apikey").exists()


def test_load_key_rejects_symlink_escape(
    temp_store: Path, tmp_path: Path, sample_key: ApiKey
) -> None:
    """load_key refuses a key file that is a symlink escaping the store."""
    outside = tmp_path / "outside.apikey"
    outside.write_text(sample_key.to_toml())
    (temp_store / "evil.apikey").symlink_to(outside)

    with pytest.raises(SystemExit) as exc_info:
        load_key(temp_store, "evil")

    assert exc_info.value.code == EXIT_VALIDATION_ERROR
