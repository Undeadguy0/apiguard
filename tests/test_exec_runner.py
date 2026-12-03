"""Tests for the command executor (exec_runner)."""

import os

import pytest

from apiguard.constants import EXIT_ERROR
from apiguard.exec_runner import exec_command

SECRET = "sk-supersecret-value-1234567890"


def test_exec_command_not_found(capsys) -> None:
    """A missing binary raises SystemExit(127) and never leaks the key."""
    with pytest.raises(SystemExit) as exc_info:
        exec_command({"MY_SECRET": SECRET}, ["/nonexistent/binary"])

    assert exc_info.value.code == 127
    captured = capsys.readouterr()
    assert SECRET not in captured.err
    assert "/nonexistent/binary" in captured.err


def test_exec_command_not_executable(tmp_path, capsys) -> None:
    """A non-executable file raises SystemExit(126) and never leaks the key."""
    script = tmp_path / "script"
    script.write_text("not executable\n")
    script.chmod(0o644)  # no execute bit -> EACCES -> PermissionError

    with pytest.raises(SystemExit) as exc_info:
        exec_command({"MY_SECRET": SECRET}, [str(script)])

    assert exc_info.value.code == 126
    captured = capsys.readouterr()
    assert SECRET not in captured.err


def test_exec_command_other_oserror(monkeypatch, capsys) -> None:
    """Any other OSError from execvpe maps to EXIT_ERROR without leaking the key."""
    def boom(*args, **kwargs):
        raise OSError("boom")

    monkeypatch.setattr(os, "execvpe", boom)

    with pytest.raises(SystemExit) as exc_info:
        exec_command({"MY_SECRET": SECRET}, ["/some/cmd"])

    assert exc_info.value.code == EXIT_ERROR
    captured = capsys.readouterr()
    assert SECRET not in captured.err
