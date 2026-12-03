"""Storage operations for API keys."""

import os
import sys
from pathlib import Path

from apiguard.constants import (
    DEFAULT_STORE,
    ENV_STORE,
    EXIT_ALREADY_EXISTS,
    EXIT_NOT_FOUND,
    EXIT_PERMISSION_DENIED,
    EXIT_VALIDATION_ERROR,
)
from apiguard.models import ApiKey
from apiguard.permissions import can_admin_key, get_current_user
from apiguard.utils import validate_key_name


def get_store_path(store_arg: Path | None = None) -> Path:
    """
    Get the store path from argument, environment, or default.

    Args:
        store_arg: Path from --store argument

    Returns:
        Resolved store path
    """
    if store_arg is not None:
        return store_arg

    if env_path := os.getenv(ENV_STORE):
        return Path(env_path)

    return DEFAULT_STORE


def ensure_store_exists(store: Path) -> None:
    """
    Verify that store directory exists and is accessible.

    Args:
        store: Store directory path

    Raises:
        SystemExit: If store doesn't exist or isn't accessible
    """
    if not store.exists():
        print(f"Error: Store directory does not exist: {store}", file=sys.stderr)
        print(f"Run 'sudo apd init --store {store}' to initialize", file=sys.stderr)
        sys.exit(EXIT_NOT_FOUND)

    if not store.is_dir():
        print(f"Error: Store path is not a directory: {store}", file=sys.stderr)
        sys.exit(EXIT_VALIDATION_ERROR)


def key_path(store: Path, name: str) -> Path:
    """
    Build the on-disk path for a key, validating the name.

    The name must match the allowed pattern and the resolved path must stay
    inside the store directory (defence against ``..`` and symlink escapes).

    Args:
        store: Store directory path
        name: Key name

    Returns:
        Path to the key file

    Raises:
        SystemExit: If the name is invalid or escapes the store
    """
    try:
        validate_key_name(name)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(EXIT_VALIDATION_ERROR)

    path = store / f"{name}.apikey"
    if not path.resolve().is_relative_to(store.resolve()):
        print(f"Error: Key name '{name}' escapes the store directory", file=sys.stderr)
        sys.exit(EXIT_VALIDATION_ERROR)

    return path


def list_keys(store: Path) -> list[str]:
    """
    List all key names in the store.

    Args:
        store: Store directory path

    Returns:
        List of key names (without .apikey extension)
    """
    ensure_store_exists(store)

    keys = []
    for path in store.glob("*.apikey"):
        if path.is_file():
            keys.append(path.stem)

    return sorted(keys)


def load_key(store: Path, name: str) -> ApiKey:
    """
    Load an API key from storage.

    Args:
        store: Store directory path
        name: Key name

    Returns:
        Loaded ApiKey instance

    Raises:
        SystemExit: If key doesn't exist or is invalid
    """
    ensure_store_exists(store)

    path = key_path(store, name)
    if not path.exists():
        print(f"Error: Key '{name}' not found", file=sys.stderr)
        sys.exit(EXIT_NOT_FOUND)

    try:
        content = path.read_text()
        return ApiKey.from_toml(content, name)
    except ValueError as e:
        print(f"Error: Failed to load key '{name}': {e}", file=sys.stderr)
        sys.exit(EXIT_VALIDATION_ERROR)
    except OSError as e:
        print(f"Error: Failed to read key '{name}': {e}", file=sys.stderr)
        sys.exit(EXIT_VALIDATION_ERROR)


def save_key(
    store: Path, key: ApiKey, force: bool = False, preserve_metadata: bool = False
) -> None:
    """
    Save an API key to storage.

    Args:
        store: Store directory path
        key: ApiKey instance to save
        force: If True, overwrite existing key
        preserve_metadata: If True, keep the existing key's admins/users/tags
            on overwrite (used by ``add --force``)

    Raises:
        SystemExit: If key exists and force=False, if the caller is not an
            admin of the existing key, or on write error
    """
    ensure_store_exists(store)

    path = key_path(store, key.name)

    if path.exists():
        if not force:
            print(
                f"Error: Key '{key.name}' already exists. Use --force to overwrite",
                file=sys.stderr,
            )
            sys.exit(EXIT_ALREADY_EXISTS)

        existing = load_key(store, key.name)
        if not can_admin_key(existing, get_current_user()):
            print(
                f"Error: Only an admin of '{key.name}' can overwrite it",
                file=sys.stderr,
            )
            sys.exit(EXIT_PERMISSION_DENIED)

        if preserve_metadata:
            key.admins = existing.admins
            key.users = existing.users
            key.tags = existing.tags

    try:
        # Write with restrictive permissions (0o660)
        path.write_text(key.to_toml())
        os.chmod(path, 0o660)
    except OSError as e:
        print(f"Error: Failed to save key '{key.name}': {e}", file=sys.stderr)
        sys.exit(EXIT_VALIDATION_ERROR)


def delete_key(store: Path, name: str) -> None:
    """
    Delete an API key from storage.

    Args:
        store: Store directory path
        name: Key name

    Raises:
        SystemExit: If key doesn't exist or on delete error
    """
    ensure_store_exists(store)

    path = key_path(store, name)
    if not path.exists():
        print(f"Error: Key '{name}' not found", file=sys.stderr)
        sys.exit(EXIT_NOT_FOUND)

    try:
        path.unlink()
    except OSError as e:
        print(f"Error: Failed to delete key '{name}': {e}", file=sys.stderr)
        sys.exit(EXIT_VALIDATION_ERROR)
