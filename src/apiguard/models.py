"""Data models for ApiGuard."""

from dataclasses import dataclass
from typing import Any

import tomli_w


@dataclass
class ApiKey:
    """
    API key data model.

    Attributes:
        name: Unique key name (matches filename without .apikey)
        key: The actual API key value
        endpoint: Provider preset name or https:// URL
        tags: List of tags for filtering and organization
        admins: List of usernames who can read/modify the key
        users: List of usernames who can exec with the key, or None for all group members
    """

    name: str
    key: str
    endpoint: str
    tags: list[str]
    admins: list[str]
    users: list[str] | None

    def to_toml(self) -> str:
        """
        Serialize to TOML format.

        Returns:
            TOML string representation
        """
        data: dict[str, Any] = {
            "name": self.name,
            "key": self.key,
            "endpoint": self.endpoint,
            "tags": self.tags,
            "admins": self.admins,
        }
        if self.users is not None:
            data["users"] = self.users

        return tomli_w.dumps(data)

    @classmethod
    def from_toml(cls, text: str, name: str) -> "ApiKey":
        """
        Deserialize from TOML format.

        Args:
            text: TOML content
            name: Key name (from filename)

        Returns:
            ApiKey instance

        Raises:
            ValueError: If TOML is invalid or missing required fields
        """
        try:
            # Use tomllib from stdlib (Python 3.11+)
            import tomllib
            data = tomllib.loads(text)
        except tomllib.TOMLDecodeError as e:
            raise ValueError(f"Invalid TOML: {e}") from e

        required = {"key", "endpoint", "tags", "admins"}
        missing = required - data.keys()
        if missing:
            raise ValueError(f"Missing required fields: {', '.join(missing)}")

        return cls(
            name=name,
            key=data["key"],
            endpoint=data["endpoint"],
            tags=data["tags"],
            admins=data["admins"],
            users=data.get("users"),
        )

    def mask_key(self) -> str:
        """
        Return masked version of the key showing only last 4 characters.

        Returns:
            Masked key (e.g., "sk-…a1b2")
        """
        from apiguard.utils import mask_key_value
        return mask_key_value(self.key)
