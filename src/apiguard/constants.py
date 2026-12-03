"""Constants for ApiGuard CLI."""

import re
from pathlib import Path

# Exit codes
EXIT_SUCCESS = 0
EXIT_ERROR = 1
EXIT_INVALID_ARGS = 2  # Managed by Typer
EXIT_NOT_FOUND = 3
EXIT_PERMISSION_DENIED = 4
EXIT_ALREADY_EXISTS = 5
EXIT_VALIDATION_ERROR = 6
EXIT_COMMAND_NOT_FOUND = 127  # exec: command not found (POSIX shell convention)
EXIT_NOT_EXECUTABLE = 126  # exec: command not executable (POSIX shell convention)

# Paths and environment
DEFAULT_STORE = Path("/var/lib/apiguard")
DEFAULT_GROUP = "key_owners"
ENV_STORE = "APIGUARD_STORE"

# Validation patterns
NAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
