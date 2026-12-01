#!/usr/bin/env python3
"""Shared Zig toolchain discovery, version check, cache, and job helpers."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import tempfile

EXPECTED_ZIG_VERSION = "0.17.1"
MAX_JOBS = 8
CACHE_ENV_VARS = ("A7_ZIG_CACHE_DIR", "A7_TEST_ZIG_CACHE")


def resolve_zig_binary() -> str | None:
    """Return A7_TEST_ZIG override if non-empty, else PATH lookup for zig."""
    override = os.environ.get("A7_TEST_ZIG", "").strip()
    if override:
        return override
    return shutil.which("zig")


def require_zig(*, expected_version: str = EXPECTED_ZIG_VERSION) -> tuple[str | None, str]:
    """Return `(zig_path, "")` or `(None, error_message)` if missing or wrong version."""
    binary = resolve_zig_binary()
    if not binary:
        return None, "zig is required (set A7_TEST_ZIG or install zig 0.17.1 on PATH)"

    try:
        proc = subprocess.run(
            [binary, "version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except OSError as exc:
        return None, f"failed to invoke zig at {binary!r}: {exc}"
    except subprocess.TimeoutExpired:
        return None, f"zig version check timed out for {binary!r}"

    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
        return None, f"zig version failed for {binary!r}: {detail}"

    version = proc.stdout.strip()
    if version != expected_version:
        return None, f"expected zig {expected_version}, got {version!r}"

    return binary, ""


def open_zig_cache() -> tuple[Path, bool]:
    """Open shared Zig local/global cache directory and return `(path, managed)`."""
    for var in CACHE_ENV_VARS:
        raw = os.environ.get(var, "").strip()
        if raw:
            cache_dir = Path(raw).resolve()
            (cache_dir / "local").mkdir(parents=True, exist_ok=True)
            (cache_dir / "global").mkdir(parents=True, exist_ok=True)
            return cache_dir, False

    cache_dir = Path(tempfile.mkdtemp(prefix="a7-zig-cache-"))
    (cache_dir / "local").mkdir(parents=True, exist_ok=True)
    (cache_dir / "global").mkdir(parents=True, exist_ok=True)
    return cache_dir, True


def zig_cache_args(cache_dir: Path) -> list[str]:
    """Return `--cache-dir` and `--global-cache-dir` CLI flags for zig."""
    return [
        "--cache-dir",
        str(cache_dir / "local"),
        "--global-cache-dir",
        str(cache_dir / "global"),
    ]


def default_jobs() -> int:
    """Bounded default worker count for parallel verification scripts."""
    return max(1, min(4, os.cpu_count() or 1))


def validate_jobs(jobs: int) -> int:
    """Validate bounded job count in `1..MAX_JOBS`."""
    if jobs < 1 or jobs > MAX_JOBS:
        raise ValueError(f"--jobs must be between 1 and {MAX_JOBS}, got {jobs}")
    return jobs
