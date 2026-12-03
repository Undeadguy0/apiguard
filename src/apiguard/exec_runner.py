"""Command execution with API key injection."""

import os
import sys
from collections.abc import Sequence

from apiguard.constants import (
    EXIT_COMMAND_NOT_FOUND,
    EXIT_ERROR,
    EXIT_NOT_EXECUTABLE,
    EXIT_VALIDATION_ERROR,
)
from apiguard.models import ApiKey
from apiguard.presets import resolve_endpoint


# Harness mappings define which environment variables to set
HARNESS_MAPPINGS: dict[str, dict[str, str]] = {
    "claude": {
        "base_url": "ANTHROPIC_BASE_URL",
        "key": "ANTHROPIC_AUTH_TOKEN",
        "model": "ANTHROPIC_MODEL",
    },
    "anthropic": {
        "base_url": "ANTHROPIC_BASE_URL",
        "key": "ANTHROPIC_API_KEY",
        "model": "ANTHROPIC_MODEL",
    },
    "openai": {
        "base_url": "OPENAI_BASE_URL",
        "key": "OPENAI_API_KEY",
        "model": "OPENAI_MODEL",
    },
    "codex": {
        "base_url": "OPENAI_BASE_URL",
        "key": "OPENAI_API_KEY",
        "model": "OPENAI_MODEL",
    },
    "opencode": {
        "base_url": "OPENAI_BASE_URL",
        "key": "OPENAI_API_KEY",
        "model": "OPENAI_MODEL",
    },
    "generic": {},
}


def build_env(
    key: ApiKey,
    harness: str,
    model: str | None,
    custom_vars: list[tuple[str, str]],
) -> dict[str, str]:
    """
    Build environment dictionary for command execution.

    Args:
        key: ApiKey to use
        harness: Harness mapping name
        model: Optional model override
        custom_vars: List of (VAR, FIELD) tuples from --set

    Returns:
        Environment dictionary

    Raises:
        SystemExit: If harness is invalid or custom var field is invalid
    """
    if harness not in HARNESS_MAPPINGS:
        print(f"Error: Unknown harness '{harness}'", file=sys.stderr)
        print(f"Available: {', '.join(sorted(HARNESS_MAPPINGS.keys()))}", file=sys.stderr)
        sys.exit(EXIT_VALIDATION_ERROR)

    # Start with current environment
    env = os.environ.copy()

    # Apply harness mapping
    mapping = HARNESS_MAPPINGS[harness]

    if "base_url" in mapping:
        env[mapping["base_url"]] = resolve_endpoint(key.endpoint)

    if "key" in mapping:
        env[mapping["key"]] = key.key

    if "model" in mapping and model:
        env[mapping["model"]] = model

    # Apply custom variables
    for var_name, field in custom_vars:
        if field == "key":
            env[var_name] = key.key
        elif field == "endpoint":
            env[var_name] = resolve_endpoint(key.endpoint)
        elif field == "name":
            env[var_name] = key.name
        else:
            print(f"Error: Invalid field '{field}' in --set", file=sys.stderr)
            print("Valid fields: key, endpoint, name", file=sys.stderr)
            sys.exit(EXIT_VALIDATION_ERROR)

    return env


def exec_command(env: dict[str, str], command: Sequence[str]) -> None:
    """
    Execute command with given environment, replacing current process.

    Args:
        env: Environment dictionary
        command: Command and arguments

    Note:
        This function does not return - it replaces the current process
    """
    # execvpe needs the command name as first argument
    try:
        os.execvpe(command[0], command, env)
    except FileNotFoundError:
        print(f"Error: command not found: {command[0]}", file=sys.stderr)
        sys.exit(EXIT_COMMAND_NOT_FOUND)
    except PermissionError:
        print(f"Error: permission denied: {command[0]}", file=sys.stderr)
        sys.exit(EXIT_NOT_EXECUTABLE)
    except OSError as e:
        print(f"Error: failed to execute {command[0]}: {e}", file=sys.stderr)
        sys.exit(EXIT_ERROR)
