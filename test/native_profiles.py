"""Build and run one A7 program under each build profile with core dumps disabled.

Delegates compilation and Zig builds to the shared helpers in `conftest`.
"""

from __future__ import annotations

from conftest import (
    PROFILES,
    ZIG_MODE,
    build_and_run,
    build_binary,
    no_core_dump,
    run_all_profiles,
)

__all__ = [
    "PROFILES",
    "ZIG_MODE",
    "build_binary",
    "no_core_dump",
    "run_profile",
    "same_output_in_every_profile",
]


def run_profile(source: str, tmp_path, zig: str, profile: str, timeout: int = 120):
    return build_and_run(
        source,
        tmp_path,
        zig,
        profile=profile,
        timeout=timeout,
        preexec_fn=no_core_dump,
    )


def same_output_in_every_profile(source: str, tmp_path, zig: str) -> str:
    """Every profile must exit 0 and print the same text."""
    return run_all_profiles(source, tmp_path, zig, preexec_fn=no_core_dump)
