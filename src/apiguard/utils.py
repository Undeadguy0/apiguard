"""Utility functions for ApiGuard."""

import getpass
import sys

from apiguard.constants import NAME_PATTERN, EXIT_VALIDATION_ERROR, EXIT_ERROR


def mask_key_value(key: str) -> str:
    """
    Mask API key showing only last 4 characters.

    Args:
        key: The API key to mask

    Returns:
        Masked key in format "sk-…a1b2"
    """
    if len(key) <= 4:
        return "…" + key
    return key[: key.find("-") + 1] + "…" + key[-4:] if "-" in key else "…" + key[-4:]


def validate_key_name(name: str) -> None:
    """
    Validate key name matches the required pattern.

    Args:
        name: Key name to validate

    Raises:
        ValueError: If name doesn't match pattern
    """
    if not NAME_PATTERN.match(name):
        raise ValueError(
            f"Invalid key name '{name}'. Must start with [a-z0-9] "
            "and contain only [a-z0-9_-], max 64 characters."
        )


def validate_key_value(key: str) -> None:
    """
    Validate API key value.

    Args:
        key: API key value to validate

    Raises:
        ValueError: If key is empty or contains internal whitespace
    """
    if not key:
        raise ValueError("API key cannot be empty")
    if key != key.strip():
        raise ValueError("API key cannot have leading or trailing whitespace")
    if any(c.isspace() for c in key):
        raise ValueError("API key cannot contain internal whitespace")


def read_key_from_input(prompt: str = "API Key: ") -> str:
    """
    Read API key from stdin with confirmation.

    Args:
        prompt: Prompt to display

    Returns:
        The API key

    Raises:
        SystemExit: If keys don't match or input is cancelled
    """
    try:
        key1 = getpass.getpass(prompt)
        key2 = getpass.getpass("Confirm API Key: ")

        if key1 != key2:
            print("Error: API keys do not match", file=sys.stderr)
            sys.exit(EXIT_VALIDATION_ERROR)

        return key1
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled", file=sys.stderr)
        sys.exit(EXIT_ERROR)
