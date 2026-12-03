"""Permission checking and user management."""

import grp
import os
import pwd
import sys

from apiguard.constants import EXIT_PERMISSION_DENIED
from apiguard.models import ApiKey


def get_current_user() -> str:
    """
    Get the current user's login name.

    Returns:
        Username of the current process's real UID
    """
    uid = os.getuid()
    return pwd.getpwuid(uid).pw_name


def is_root() -> bool:
    """
    Check if current process has root privileges.

    Returns:
        True if effective UID is 0
    """
    return os.geteuid() == 0


def is_member_of_group(user: str, group: str) -> bool:
    """
    Check if user is a member of the specified group.

    Args:
        user: Username to check
        group: Group name

    Returns:
        True if user is in the group
    """
    try:
        group_info = grp.getgrnam(group)
        user_info = pwd.getpwnam(user)

        # Check if user's primary group matches
        if user_info.pw_gid == group_info.gr_gid:
            return True

        # Check if user is in group's member list
        return user in group_info.gr_mem
    except KeyError:
        return False


def can_access_key(key: ApiKey, user: str, group: str) -> bool:
    """
    Check if user can execute commands with this key.

    Args:
        key: ApiKey to check
        user: Username
        group: Group name (key_owners)

    Returns:
        True if user can exec with the key
    """
    # Root can always access
    if user == "root":
        return True

    # Admins can always access
    if user in key.admins:
        return True

    # If users is None, all group members can access
    if key.users is None:
        return is_member_of_group(user, group)

    # Otherwise check explicit user list
    return user in key.users


def can_admin_key(key: ApiKey, user: str) -> bool:
    """
    Check if user is an admin of this key.

    Args:
        key: ApiKey to check
        user: Username

    Returns:
        True if user is an admin or root
    """
    return user == "root" or user in key.admins


def check_group_membership(group: str) -> None:
    """
    Verify current user is a member of the group.

    Args:
        group: Group name to check

    Raises:
        SystemExit: If user is not a member
    """
    user = get_current_user()

    if not is_root() and not is_member_of_group(user, group):
        print(
            f"Error: User '{user}' is not a member of group '{group}'",
            file=sys.stderr,
        )
        print(f"Contact your administrator to run: sudo usermod -aG {group} {user}", file=sys.stderr)
        sys.exit(EXIT_PERMISSION_DENIED)
