"""Tests for utility functions."""

import sys
from io import StringIO
from unittest.mock import patch

import pytest

from apiguard.constants import EXIT_VALIDATION_ERROR
from apiguard.utils import (
    mask_key_value,
    read_key_from_input,
    validate_key_name,
    validate_key_value,
)


class TestMaskKeyValue:
    """Tests for mask_key_value function."""

    def test_standard_key_with_prefix(self) -> None:
        """Test masking standard key with prefix."""
        key = "sk-ant-api03-1234567890abcdef"
        masked = mask_key_value(key)

        assert masked.startswith("sk-")
        assert masked.endswith("cdef")
        assert "…" in masked

    def test_short_key(self) -> None:
        """Test masking very short key."""
        key = "abc"
        masked = mask_key_value(key)
        assert masked == "…abc"

    def test_key_without_dash(self) -> None:
        """Test masking key without dashes."""
        key = "1234567890abcdef"
        masked = mask_key_value(key)
        assert masked == "…cdef"

    def test_empty_key(self) -> None:
        """Test masking empty key."""
        key = ""
        masked = mask_key_value(key)
        assert masked == "…"


class TestValidateKeyName:
    """Tests for validate_key_name function."""

    def test_valid_names(self) -> None:
        """Test valid key names."""
        valid_names = [
            "a",
            "test",
            "my-key",
            "my_key",
            "test123",
            "0test",
            "a" * 64,  # max length
        ]

        for name in valid_names:
            validate_key_name(name)  # Should not raise

    def test_invalid_start_character(self) -> None:
        """Test names starting with invalid characters."""
        invalid_names = [
            "-test",
            "_test",
            "Test",  # uppercase
        ]

        for name in invalid_names:
            with pytest.raises(ValueError, match="Invalid key name"):
                validate_key_name(name)

    def test_invalid_characters(self) -> None:
        """Test names with invalid characters."""
        invalid_names = [
            "test key",
            "test.key",
            "test@key",
            "test!",
        ]

        for name in invalid_names:
            with pytest.raises(ValueError, match="Invalid key name"):
                validate_key_name(name)

    def test_too_long(self) -> None:
        """Test name exceeding max length."""
        name = "a" * 65
        with pytest.raises(ValueError, match="Invalid key name"):
            validate_key_name(name)

    def test_empty_name(self) -> None:
        """Test empty name."""
        with pytest.raises(ValueError, match="Invalid key name"):
            validate_key_name("")


class TestValidateKeyValue:
    """Tests for validate_key_value function."""

    def test_valid_key(self) -> None:
        """Test valid key value."""
        validate_key_value("sk-ant-test123456")  # Should not raise

    def test_empty_key(self) -> None:
        """Test empty key."""
        with pytest.raises(ValueError, match="cannot be empty"):
            validate_key_value("")

    def test_key_with_leading_whitespace(self) -> None:
        """Test key with leading whitespace."""
        with pytest.raises(ValueError, match="leading or trailing whitespace"):
            validate_key_value("  sk-ant-test")

    def test_key_with_trailing_whitespace(self) -> None:
        """Test key with trailing whitespace."""
        with pytest.raises(ValueError, match="leading or trailing whitespace"):
            validate_key_value("sk-ant-test  ")

    def test_key_with_internal_whitespace(self) -> None:
        """Test key with internal whitespace."""
        with pytest.raises(ValueError, match="internal whitespace"):
            validate_key_value("sk-ant test")


class TestReadKeyFromInput:
    """Tests for read_key_from_input function."""

    def test_matching_keys(self) -> None:
        """Test reading matching keys."""
        with patch("getpass.getpass") as mock_getpass:
            mock_getpass.side_effect = ["test_key", "test_key"]

            result = read_key_from_input()
            assert result == "test_key"

    def test_non_matching_keys(self) -> None:
        """Test reading non-matching keys."""
        with patch("getpass.getpass") as mock_getpass:
            mock_getpass.side_effect = ["test_key", "different_key"]

            with pytest.raises(SystemExit) as exc_info:
                read_key_from_input()

            assert exc_info.value.code == EXIT_VALIDATION_ERROR

    def test_keyboard_interrupt(self) -> None:
        """Test handling keyboard interrupt."""
        with patch("getpass.getpass") as mock_getpass:
            mock_getpass.side_effect = KeyboardInterrupt()

            with pytest.raises(SystemExit):
                read_key_from_input()

    def test_eof_error(self) -> None:
        """Test handling EOF error."""
        with patch("getpass.getpass") as mock_getpass:
            mock_getpass.side_effect = EOFError()

            with pytest.raises(SystemExit):
                read_key_from_input()
