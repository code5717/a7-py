"""Verify a7.cli.doctor_capabilities() stays in exact sync with CLI enums and argparse flags."""

from __future__ import annotations

import contextlib
import io
import re
import sys

import pytest

from a7 import cli
from a7.backends import list_backends
from a7.backends.zig import ZIG_OPTIMIZE_MODE
from a7.compile import CompileMode, ExitCode, JSON_SCHEMA_VERSION, OutputFormat


def _capture_help(argv: list[str]) -> str:
    buffer = io.StringIO()
    saved_argv = sys.argv
    try:
        sys.argv = ["a7", *argv]
        with contextlib.redirect_stdout(buffer):
            with pytest.raises(SystemExit) as exc_info:
                if argv and argv[0] in cli.COMMANDS:
                    cli.workflow(argv)
                else:
                    cli.main()
        assert exc_info.value.code == 0
    finally:
        sys.argv = saved_argv
    return buffer.getvalue()


def _parse_help_options(help_text: str) -> tuple[set[str], dict[str, str]]:
    """Extract registered long flags and short-to-long aliases from argparse help output."""
    assert "options:" in help_text, f"Missing 'options:' section in help output:\n{help_text}"
    options_block = help_text.split("options:", 1)[1]
    long_flags: set[str] = set()
    short_aliases: dict[str, str] = {}
    for line in options_block.splitlines():
        if line and not line[0].isspace():
            # Reached the epilog section after argparse's indented options block.
            break
        short_first = re.match(r"^\s+(-[a-zA-Z])(?:\s+\S+)?,\s+(--[a-z0-9-]+)", line)
        if short_first:
            short, long_opt = short_first.group(1), short_first.group(2)
            short_aliases[short] = long_opt
            long_flags.add(long_opt)
            continue
        long_first = re.match(r"^\s+(--[a-z0-9-]+)(?:\s+\S+)?,\s+(-[a-zA-Z])\b", line)
        if long_first:
            long_opt, short = long_first.group(1), long_first.group(2)
            short_aliases[short] = long_opt
            long_flags.add(long_opt)
            continue
        long_match = re.match(r"^\s+(--[a-z0-9-]+)", line)
        if long_match:
            long_flags.add(long_match.group(1))
    return long_flags, short_aliases


def test_doctor_capabilities_matches_compiler_enums_and_backends():
    caps = cli.doctor_capabilities()

    assert caps["commands"] == list(cli.COMMANDS)
    assert caps["modes"] == [mode.value for mode in CompileMode]
    assert caps["formats"] == [fmt.value for fmt in OutputFormat]
    assert caps["backends"] == list(list_backends())
    assert caps["profiles"] == list(ZIG_OPTIMIZE_MODE)
    assert caps["json_schema_version"] == JSON_SCHEMA_VERSION

    expected_exit_keys = {str(int(code)) for code in ExitCode}
    assert set(caps["exit_codes"]) == expected_exit_keys
    assert all(isinstance(label, str) and label for label in caps["exit_codes"].values())


def test_doctor_capabilities_flags_match_live_argparse_parsers():
    caps = cli.doctor_capabilities()
    flags = caps["flags"]

    file_first_long, all_short_aliases = _parse_help_options(_capture_help(["--help"]))
    assert set(flags["file_first"]) == file_first_long, (
        f"file_first flag drift: missing={sorted(file_first_long - set(flags['file_first']))}, "
        f"extra={sorted(set(flags['file_first']) - file_first_long)}"
    )

    for command in cli.COMMANDS:
        cmd_long, cmd_short = _parse_help_options(_capture_help([command, "--help"]))
        # Argparse adds --help to every subcommand automatically; doctor_capabilities
        # lists subcommand-specific options under flags[command].
        expected_cmd_flags = cmd_long - {"--help"}
        assert set(flags[command]) == expected_cmd_flags, (
            f"'{command}' flag drift: missing={sorted(expected_cmd_flags - set(flags[command]))}, "
            f"extra={sorted(set(flags[command]) - expected_cmd_flags)}"
        )
        for short, long_opt in cmd_short.items():
            if short in all_short_aliases:
                assert all_short_aliases[short] == long_opt
            else:
                all_short_aliases[short] = long_opt

    assert flags["short_aliases"] == all_short_aliases
