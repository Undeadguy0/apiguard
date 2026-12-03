"""Provider presets for common LLM services."""

import sys
from dataclasses import dataclass

from apiguard.constants import EXIT_VALIDATION_ERROR


@dataclass
class Preset:
    """
    Provider preset configuration.

    Attributes:
        name: Preset identifier
        base_url: Base URL for the API
        default_harness: Default harness mapping name
    """

    name: str
    base_url: str
    default_harness: str


PRESETS: dict[str, Preset] = {
    "anthropic": Preset("anthropic", "https://api.anthropic.com", "anthropic"),
    "openai": Preset("openai", "https://api.openai.com/v1", "openai"),
    "xai": Preset("xai", "https://api.x.ai/v1", "openai"),
    "qwen": Preset("qwen", "https://dashscope.aliyuncs.com/compatible-mode/v1", "openai"),
    "deepseek": Preset("deepseek", "https://api.deepseek.com", "openai"),
    "openrouter": Preset("openrouter", "https://openrouter.ai/api/v1", "openai"),
    "gemini": Preset("gemini", "https://generativelanguage.googleapis.com/v1beta", "generic"),
}


def resolve_endpoint(endpoint: str) -> str:
    """
    Resolve endpoint to full URL.

    Args:
        endpoint: Preset name or https:// URL

    Returns:
        Full URL

    Raises:
        SystemExit: If endpoint is invalid
    """
    # Check if it's a preset
    if endpoint in PRESETS:
        return PRESETS[endpoint].base_url

    # Validate as URL
    if not endpoint.startswith("https://"):
        print(
            f"Error: Invalid endpoint '{endpoint}'. Must be a preset name or https:// URL",
            file=sys.stderr,
        )
        print(f"Available presets: {', '.join(sorted(PRESETS.keys()))}", file=sys.stderr)
        sys.exit(EXIT_VALIDATION_ERROR)

    return endpoint


def get_default_harness(endpoint: str) -> str | None:
    """
    Get default harness for an endpoint.

    Args:
        endpoint: Preset name or URL

    Returns:
        Harness name or None if no default
    """
    if endpoint in PRESETS:
        return PRESETS[endpoint].default_harness
    return None
