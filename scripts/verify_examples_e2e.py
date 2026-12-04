#!/usr/bin/env python3
"""Compile, build, run, and verify outputs for all A7 examples."""

from __future__ import annotations

from pathlib import Path
import sys

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from verify_examples_common import run_zig_verification  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(run_zig_verification())
