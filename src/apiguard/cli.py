"""CLI commands for ApiGuard."""

import grp
import os
import pwd
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from apiguard import __version__
from apiguard.constants import (
    DEFAULT_GROUP,
    DEFAULT_STORE,
    ENV_STORE,
    EXIT_ALREADY_EXISTS,
    EXIT_ERROR,
    EXIT_NOT_FOUND,
    EXIT_PERMISSION_DENIED,
    EXIT_SUCCESS,
    EXIT_VALIDATION_ERROR,
)
from apiguard.exec_runner import HARNESS_MAPPINGS, build_env, exec_command
from apiguard.models import ApiKey
from apiguard.permissions import (
    can_access_key,
    can_admin_key,
    check_group_membership,
    get_current_user,
    is_root,
)
from apiguard.presets import PRESETS, get_default_harness, resolve_endpoint
from apiguard.storage import (
    delete_key,
    get_store_path,
    key_path,
    list_keys,
    load_key,
    save_key,
)
from apiguard.utils import (
    mask_key_value,
    read_key_from_input,
    validate_key_name,
    validate_key_value,
)

app = typer.Typer(
    help="ApiGuard - Secure LLM API key management", pretty_exceptions_show_locals=False
)
console = Console()


class Context:
    """Global context for CLI commands."""

    def __init__(self) -> None:
        self.store: Path | None = None
        self.quiet: bool = False


ctx_obj = Context()


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    store: Path | None = typer.Option(
        None,
        "--store",
        envvar=ENV_STORE,
        help="Path to key storage directory",
    ),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Only show errors"),
    version: bool = typer.Option(False, "--version", help="Show version and exit"),
) -> None:
    """ApiGuard - Secure LLM API key management."""
    if version:
        print(f"apiguard {__version__}")
        raise typer.Exit()

    # Only show help if no command was invoked
    if ctx.invoked_subcommand is None:
        print(ctx.get_help())
        raise typer.Exit()

    ctx_obj.store = store
    ctx_obj.quiet = quiet


@app.command()
def init(
    store: Path = typer.Option(DEFAULT_STORE, "--store", help="Storage directory path"),
    group: str = typer.Option(DEFAULT_GROUP, "--group", help="Group name"),
    add_user: list[str] = typer.Option(
        ...,
        "--add-user",
        "-u",
        help="Username to add to group (repeatable, at least one required)",
    ),
) -> None:
    """
    Initialize ApiGuard storage (requires root).

    Creates group, adds users, and sets up storage directory with correct permissions.
    """
    # Check root
    if not is_root():
        console.print("[red]Error: init command requires root privileges[/red]")
        console.print("Run with: sudo apd init --add-user USERNAME")
        sys.exit(EXIT_PERMISSION_DENIED)

    if not add_user:
        console.print("[red]Error: At least one --add-user is required[/red]")
        sys.exit(EXIT_VALIDATION_ERROR)

    # Validate all usernames exist
    for username in add_user:
        try:
            pwd.getpwnam(username)
        except KeyError:
            console.print(f"[red]Error: User '{username}' does not exist[/red]")
            sys.exit(EXIT_VALIDATION_ERROR)

    # Create group if it doesn't exist
    try:
        grp.getgrnam(group)
        if not ctx_obj.quiet:
            console.print(f"Group '{group}' already exists")
    except KeyError:
        try:
            subprocess.run(["groupadd", group], check=True, capture_output=True)
            if not ctx_obj.quiet:
                console.print(f"[green]✓[/green] Created group '{group}'")
        except subprocess.CalledProcessError as e:
            console.print(f"[red]Error creating group: {e.stderr.decode()}[/red]")
            sys.exit(EXIT_ERROR)

    # Add users to group
    for username in add_user:
        try:
            subprocess.run(
                ["usermod", "-aG", group, username],
                check=True,
                capture_output=True,
            )
            if not ctx_obj.quiet:
                console.print(f"[green]✓[/green] Added '{username}' to group '{group}'")
        except subprocess.CalledProcessError as e:
            console.print(f"[red]Error adding user {username}: {e.stderr.decode()}[/red]")
            sys.exit(EXIT_ERROR)

    # Create store directory
    if store.exists():
        if not ctx_obj.quiet:
            console.print(f"Store directory already exists: {store}")
    else:
        try:
            store.mkdir(parents=True, mode=0o2770)
            if not ctx_obj.quiet:
                console.print(f"[green]✓[/green] Created store directory: {store}")
        except OSError as e:
            console.print(f"[red]Error creating directory: {e}[/red]")
            sys.exit(EXIT_ERROR)

    # Set ownership and permissions
    try:
        group_info = grp.getgrnam(group)
        os.chown(store, 0, group_info.gr_gid)  # root:group
        os.chmod(store, 0o2770)  # setgid + rwxrwx---

        if not ctx_obj.quiet:
            console.print(f"[green]✓[/green] Set permissions: {store} → root:{group} 2770")
    except (OSError, KeyError) as e:
        console.print(f"[red]Error setting permissions: {e}[/red]")
        sys.exit(EXIT_ERROR)

    console.print("\n[green]✓ Initialization complete![/green]")
    console.print(f"\n[yellow]Note:[/yellow] Added users must log out and back in")
    console.print(f"      (or run 'newgrp {group}') for group membership to take effect.")


@app.command()
def add(
    name: str = typer.Argument(..., help="Unique key name"),
    endpoint: str = typer.Option(..., "--endpoint", "-e", help="Provider preset or https:// URL"),
    tag: list[str] = typer.Option([], "--tag", "-t", help="Tag (repeatable)"),
    admin: list[str] = typer.Option([], "--admin", "-a", help="Admin username (repeatable)"),
    user: list[str] = typer.Option([], "--user", "-u", help="User username (repeatable)"),
    key_stdin: bool = typer.Option(False, "--key-stdin", help="Read key from stdin"),
    key_env: str | None = typer.Option(
        None, "--key-env", help="Read key from environment variable"
    ),
    force: bool = typer.Option(False, "--force", "-f", help="Overwrite existing key"),
) -> None:
    """Add a new API key."""
    store = get_store_path(ctx_obj.store)
    check_group_membership(DEFAULT_GROUP)

    # Validate name
    try:
        validate_key_name(name)
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(EXIT_VALIDATION_ERROR)

    # Read key value
    if key_stdin:
        key_value = sys.stdin.read().strip()
    elif key_env:
        key_value = os.getenv(key_env, "")
        if not key_value:
            console.print(f"[red]Error: Environment variable '{key_env}' not set[/red]")
            sys.exit(EXIT_VALIDATION_ERROR)
    else:
        key_value = read_key_from_input()

    # Validate key
    try:
        validate_key_value(key_value)
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(EXIT_VALIDATION_ERROR)

    # Resolve endpoint (validates it)
    _ = resolve_endpoint(endpoint)

    # Set admins and users
    admins = admin if admin else [get_current_user()]
    users = user if user else None

    # Create and save key
    api_key = ApiKey(
        name=name,
        key=key_value,
        endpoint=endpoint,
        tags=tag,
        admins=admins,
        users=users,
    )

    save_key(store, api_key, force=force, preserve_metadata=True)

    if not ctx_obj.quiet:
        console.print(f"[green]✓[/green] Added key '{name}' ({api_key.mask_key()})")


@app.command("list")
def list_cmd(
    tag: list[str] = typer.Option([], "--tag", "-t", help="Filter by tag (all required)"),
    provider: str | None = typer.Option(None, "--provider", "-p", help="Filter by preset"),
    format_type: str = typer.Option("table", "--format", help="Output format: table, json, names"),
) -> None:
    """List API keys."""
    store = get_store_path(ctx_obj.store)
    check_group_membership(DEFAULT_GROUP)

    key_names = list_keys(store)
    current_user = get_current_user()

    # Load and filter keys
    visible_keys: list[ApiKey] = []
    for key_name in key_names:
        try:
            key = load_key(store, key_name)

            # Check access
            if not can_access_key(key, current_user, DEFAULT_GROUP):
                continue

            # Apply filters
            if tag and not all(t in key.tags for t in tag):
                continue

            if provider and key.endpoint != provider:
                continue

            visible_keys.append(key)
        except SystemExit:
            # Key load failed, skip it
            continue

    if format_type == "names":
        for key in visible_keys:
            print(key.name)
    elif format_type == "json":
        import json

        data = [
            {
                "name": key.name,
                "endpoint": key.endpoint,
                "tags": key.tags,
                "admins": key.admins,
                "users": key.users,
                "key": key.mask_key(),
            }
            for key in visible_keys
        ]
        print(json.dumps(data, indent=2))
    else:  # table
        if not visible_keys:
            console.print("No keys found")
            return

        table = Table(title="API Keys")
        table.add_column("Name", style="cyan")
        table.add_column("Endpoint", style="green")
        table.add_column("Tags")
        table.add_column("Admins")
        table.add_column("Users")
        table.add_column("Key", style="yellow")

        for key in visible_keys:
            table.add_row(
                key.name,
                key.endpoint,
                ", ".join(key.tags) if key.tags else "-",
                ", ".join(key.admins),
                ", ".join(key.users) if key.users else "all",
                key.mask_key(),
            )

        console.print(table)


@app.command()
def providers(
    format_type: str = typer.Option("table", "--format", help="Output format: table, json"),
) -> None:
    """List available provider presets."""
    if format_type == "json":
        import json

        data = [
            {
                "name": preset.name,
                "base_url": preset.base_url,
                "default_harness": preset.default_harness,
            }
            for preset in PRESETS.values()
        ]
        print(json.dumps(data, indent=2))
    else:  # table
        table = Table(title="Provider Presets")
        table.add_column("Name", style="cyan")
        table.add_column("Base URL", style="green")
        table.add_column("Default Harness", style="yellow")

        for preset in sorted(PRESETS.values(), key=lambda p: p.name):
            table.add_row(preset.name, preset.base_url, preset.default_harness)

        console.print(table)


@app.command()
def show(
    name: str = typer.Argument(..., help="Key name"),
    format_type: str = typer.Option("table", "--format", help="Output format: table, json"),
) -> None:
    """Show details of a specific key."""
    store = get_store_path(ctx_obj.store)
    check_group_membership(DEFAULT_GROUP)

    key = load_key(store, name)
    current_user = get_current_user()

    if not can_access_key(key, current_user, DEFAULT_GROUP):
        console.print(f"[red]Error: Permission denied for key '{name}'[/red]")
        sys.exit(EXIT_PERMISSION_DENIED)

    if format_type == "json":
        import json

        path = key_path(store, name)
        data = {
            "name": key.name,
            "endpoint": key.endpoint,
            "tags": key.tags,
            "admins": key.admins,
            "users": key.users,
            "key": key.mask_key(),
            "path": str(path),
            "modified": path.stat().st_mtime if path.exists() else None,
        }
        print(json.dumps(data, indent=2))
    else:  # table
        table = Table(title=f"Key: {name}")
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Name", key.name)
        table.add_row("Endpoint", key.endpoint)
        table.add_row("Tags", ", ".join(key.tags) if key.tags else "-")
        table.add_row("Admins", ", ".join(key.admins))
        table.add_row("Users", ", ".join(key.users) if key.users else "all")
        table.add_row("Key", key.mask_key())

        path = key_path(store, name)
        table.add_row("Path", str(path))

        if path.exists():
            import datetime

            mtime = datetime.datetime.fromtimestamp(path.stat().st_mtime)
            table.add_row("Modified", mtime.strftime("%Y-%m-%d %H:%M:%S"))

        console.print(table)


@app.command()
def edit(
    name: str = typer.Argument(..., help="Key name"),
    endpoint: str | None = typer.Option(None, "--endpoint", help="New endpoint"),
    add_tag: list[str] = typer.Option([], "--add-tag", help="Add tag (repeatable)"),
    remove_tag: list[str] = typer.Option([], "--remove-tag", help="Remove tag (repeatable)"),
    add_admin: list[str] = typer.Option([], "--add-admin", help="Add admin (repeatable)"),
    remove_admin: list[str] = typer.Option([], "--remove-admin", help="Remove admin (repeatable)"),
    add_user: list[str] = typer.Option([], "--add-user", help="Add user (repeatable)"),
    remove_user: list[str] = typer.Option([], "--remove-user", help="Remove user (repeatable)"),
    clear_users: bool = typer.Option(False, "--clear-users", help="Set users to None (all)"),
    rename: str | None = typer.Option(None, "--rename", help="New key name"),
) -> None:
    """Edit key metadata (admin only)."""
    store = get_store_path(ctx_obj.store)
    check_group_membership(DEFAULT_GROUP)

    key = load_key(store, name)
    current_user = get_current_user()

    if not can_admin_key(key, current_user):
        console.print(f"[red]Error: Only admins can edit key '{name}'[/red]")
        sys.exit(EXIT_PERMISSION_DENIED)

    # Check that at least one option is provided
    if not any(
        [
            endpoint,
            add_tag,
            remove_tag,
            add_admin,
            remove_admin,
            add_user,
            remove_user,
            clear_users,
            rename,
        ]
    ):
        console.print("[red]Error: At least one edit option required[/red]")
        sys.exit(EXIT_VALIDATION_ERROR)

    # Apply changes
    if endpoint:
        _ = resolve_endpoint(endpoint)  # Validate
        key.endpoint = endpoint

    for tag in add_tag:
        if tag not in key.tags:
            key.tags.append(tag)

    for tag in remove_tag:
        if tag in key.tags:
            key.tags.remove(tag)

    for admin_user in add_admin:
        if admin_user not in key.admins:
            key.admins.append(admin_user)

    for admin_user in remove_admin:
        if admin_user in key.admins:
            key.admins.remove(admin_user)

    # Validate at least one admin remains
    if not key.admins:
        console.print("[red]Error: Cannot remove last admin[/red]")
        sys.exit(EXIT_VALIDATION_ERROR)

    if clear_users:
        key.users = None
    elif add_user or remove_user:
        if key.users is None:
            key.users = []

        for username in add_user:
            if username not in key.users:
                key.users.append(username)

        for username in remove_user:
            if username in key.users:
                key.users.remove(username)

    # Handle rename
    if rename:
        try:
            validate_key_name(rename)
        except ValueError as e:
            console.print(f"[red]Error: {e}[/red]")
            sys.exit(EXIT_VALIDATION_ERROR)

        # Delete old, save with new name
        delete_key(store, name)
        key.name = rename
        save_key(store, key, force=False)

        if not ctx_obj.quiet:
            console.print(f"[green]✓[/green] Renamed '{name}' to '{rename}'")
    else:
        # Save with same name
        save_key(store, key, force=True)

        if not ctx_obj.quiet:
            console.print(f"[green]✓[/green] Updated key '{name}'")


@app.command()
def rotate(
    name: str = typer.Argument(..., help="Key name"),
    key_stdin: bool = typer.Option(False, "--key-stdin", help="Read key from stdin"),
    key_env: str | None = typer.Option(
        None, "--key-env", help="Read key from environment variable"
    ),
) -> None:
    """Rotate (replace) the key value (admin only)."""
    store = get_store_path(ctx_obj.store)
    check_group_membership(DEFAULT_GROUP)

    key = load_key(store, name)
    current_user = get_current_user()

    if not can_admin_key(key, current_user):
        console.print(f"[red]Error: Only admins can rotate key '{name}'[/red]")
        sys.exit(EXIT_PERMISSION_DENIED)

    # Read new key value
    if key_stdin:
        key_value = sys.stdin.read().strip()
    elif key_env:
        key_value = os.getenv(key_env, "")
        if not key_value:
            console.print(f"[red]Error: Environment variable '{key_env}' not set[/red]")
            sys.exit(EXIT_VALIDATION_ERROR)
    else:
        key_value = read_key_from_input("New API Key: ")

    # Validate key
    try:
        validate_key_value(key_value)
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(EXIT_VALIDATION_ERROR)

    # Update key
    key.key = key_value
    save_key(store, key, force=True)

    if not ctx_obj.quiet:
        console.print(f"[green]✓[/green] Rotated key '{name}'")


@app.command()
def remove(
    name: str = typer.Argument(..., help="Key name"),
    yes: bool = typer.Option(False, "--yes", help="Skip confirmation"),
) -> None:
    """Remove an API key (admin only)."""
    store = get_store_path(ctx_obj.store)
    check_group_membership(DEFAULT_GROUP)

    key = load_key(store, name)
    current_user = get_current_user()

    if not can_admin_key(key, current_user):
        console.print(f"[red]Error: Only admins can remove key '{name}'[/red]")
        sys.exit(EXIT_PERMISSION_DENIED)

    # Confirm removal
    if not yes:
        # Check if running in interactive mode
        if not sys.stdin.isatty():
            console.print("[red]Error: Cannot confirm in non-interactive mode. Use --yes[/red]")
            sys.exit(EXIT_ERROR)

        # Use typer.confirm for interactive confirmation
        if not typer.confirm(f"Remove key '{name}'?", default=False):
            console.print("Cancelled")
            sys.exit(EXIT_SUCCESS)

    delete_key(store, name)

    if not ctx_obj.quiet:
        console.print(f"[green]✓[/green] Removed key '{name}'")


@app.command("print")
def print_cmd(
    name: str = typer.Argument(..., help="Key name"),
    no_newline: bool = typer.Option(False, "--no-newline", "-n", help="Don't print newline"),
) -> None:
    """Print the key value (admin only)."""
    store = get_store_path(ctx_obj.store)
    check_group_membership(DEFAULT_GROUP)

    key = load_key(store, name)
    current_user = get_current_user()

    if not can_admin_key(key, current_user):
        print("Error: Permission denied", file=sys.stderr)
        sys.exit(EXIT_PERMISSION_DENIED)

    # Print key value directly to stdout
    if no_newline:
        sys.stdout.write(key.key)
    else:
        print(key.key)


@app.command("exec", context_settings={"allow_extra_args": True, "ignore_unknown_options": True})
def exec_cmd(
    ctx: typer.Context,
    name: str = typer.Argument(..., help="Key name"),
    harness: str | None = typer.Option(None, "--harness", "-H", help="Harness mapping"),
    set_var: list[str] = typer.Option([], "--set", help="Set VAR=FIELD (repeatable)"),
    model: str | None = typer.Option(None, "--model", "-m", help="Model name"),
) -> None:
    """Execute command with API key in environment."""
    store = get_store_path(ctx_obj.store)
    check_group_membership(DEFAULT_GROUP)

    key = load_key(store, name)
    current_user = get_current_user()

    if not can_access_key(key, current_user, DEFAULT_GROUP):
        console.print(f"[red]Error: Permission denied for key '{name}'[/red]")
        sys.exit(EXIT_PERMISSION_DENIED)

    # Get command (everything after --)
    command = ctx.args
    if not command:
        console.print("[red]Error: No command specified. Use: apd exec KEY -- COMMAND[/red]")
        sys.exit(EXIT_VALIDATION_ERROR)

    # Determine harness
    if harness is None:
        harness = get_default_harness(key.endpoint)
        if harness is None:
            harness = "generic"

    # Parse --set options
    custom_vars: list[tuple[str, str]] = []
    for var_spec in set_var:
        if "=" not in var_spec:
            console.print(f"[red]Error: Invalid --set format: '{var_spec}'. Use VAR=FIELD[/red]")
            sys.exit(EXIT_VALIDATION_ERROR)

        var_name, field = var_spec.split("=", 1)
        custom_vars.append((var_name, field))

    # Build environment
    env = build_env(key, harness, model, custom_vars)

    # Execute (does not return)
    exec_command(env, command)


@app.command()
def tags() -> None:
    """List all tags and their usage count."""
    store = get_store_path(ctx_obj.store)
    check_group_membership(DEFAULT_GROUP)

    key_names = list_keys(store)
    current_user = get_current_user()

    # Count tags
    tag_counts: dict[str, int] = {}
    for key_name in key_names:
        try:
            key = load_key(store, key_name)

            # Check access
            if not can_access_key(key, current_user, DEFAULT_GROUP):
                continue

            for tag in key.tags:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
        except SystemExit:
            continue

    if not tag_counts:
        console.print("No tags found")
        return

    table = Table(title="Tags")
    table.add_column("Tag", style="cyan")
    table.add_column("Count", style="green", justify="right")

    for tag in sorted(tag_counts.keys()):
        table.add_row(tag, str(tag_counts[tag]))

    console.print(table)


if __name__ == "__main__":
    app()
