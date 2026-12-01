"""Tests for pipeline tooling, script preflight checks, and gate selection modes."""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load_script(relative: str):
    name = Path(relative).stem.replace("-", "_")
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_mutation_targets_are_fresh_and_unique() -> None:
    proc = subprocess.run(
        [sys.executable, "scripts/mutation_harness.py", "--validate"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    assert "mutation-targets:" in proc.stdout
    assert "valid" in proc.stdout


def test_mutation_harness_verifies_real_and_control_mutants(tmp_path: Path, monkeypatch) -> None:
    harness = _load_script("scripts/mutation_harness.py")
    target = tmp_path / "dummy.py"
    target.write_text("x = 1\ny = 2\n", encoding="utf-8")

    mutants = [
        harness.Mutant(
            name="real-mutant",
            file="dummy.py",
            original="x = 1",
            replacement="x = 99",
            defect="breaks x",
            caught_by="test",
            is_control=False,
        ),
        harness.Mutant(
            name="control-mutant",
            file="dummy.py",
            original="y = 2",
            replacement="y = 2  # control",
            defect="no-op",
            caught_by="nothing",
            is_control=True,
        ),
    ]

    monkeypatch.setattr(harness, "ROOT", tmp_path)
    monkeypatch.setattr(harness, "MUTANTS", mutants)

    # Case 1: real mutant caught (failed=True), control survived (failed=False) -> exit 0.
    monkeypatch.setattr(
        harness,
        "run_suite",
        lambda **_kw: ("x = 99" in target.read_text(encoding="utf-8"), ""),
    )
    assert harness.check_mutants(allow_dirty=True) == 0
    assert target.read_text(encoding="utf-8") == "x = 1\ny = 2\n"

    # Case 2: real mutant survives -> exit 1.
    monkeypatch.setattr(harness, "run_suite", lambda **_kw: (False, ""))
    assert harness.check_mutants(allow_dirty=True) == 1
    assert target.read_text(encoding="utf-8") == "x = 1\ny = 2\n"

    # Case 3: control mutant fails -> exit 1 (harness/coupling bug).
    monkeypatch.setattr(
        harness,
        "run_suite",
        lambda **_kw: (
            "x = 99" in target.read_text(encoding="utf-8")
            or "# control" in target.read_text(encoding="utf-8"),
            "",
        ),
    )
    assert harness.check_mutants(allow_dirty=True) == 1
    assert target.read_text(encoding="utf-8") == "x = 1\ny = 2\n"


def test_verify_sources_check_passes_all_examples_benches_and_library(tmp_path: Path) -> None:
    report = tmp_path / "source-check.json"
    proc = subprocess.run(
        [sys.executable, "scripts/verify_sources_check.py", "--json-report", str(report)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    expected_total = (
        len(list((ROOT / "examples").glob("*.a7")))
        + len(list((ROOT / "bench").glob("*.a7")))
        + 1
    )
    assert f"Source compile check: {expected_total}/{expected_total} ok" in proc.stdout
    payload = json.loads(report.read_text(encoding="utf-8"))
    assert payload["ok"] is True
    assert payload["passed"] == payload["total"] == expected_total


@pytest.mark.parametrize(
    "script_args",
    [
        ["scripts/verify_examples_e2e.py"],
        ["scripts/build_examples.py"],
        ["scripts/bench_perf.py"],
    ],
)
def test_zig_scripts_fail_cleanly_without_zig(tmp_path: Path, script_args: list[str]) -> None:
    env = os.environ.copy()
    env["PATH"] = str(tmp_path)
    env.pop("A7_TEST_ZIG", None)
    proc = subprocess.run(
        [sys.executable, *script_args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "zig" in proc.stderr.lower()
    assert "Traceback" not in proc.stderr


def test_gate_no_zig_and_fast_modes(tmp_path: Path) -> None:
    calls = tmp_path / "uv-args"
    uv_bin = tmp_path / "uv"
    uv_bin.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$A7_TEST_UV_ARGUMENTS"\n', encoding="utf-8")
    uv_bin.chmod(0o755)
    env = {
        **os.environ,
        "PATH": str(tmp_path) + os.pathsep + os.environ["PATH"],
        "A7_TEST_UV_ARGUMENTS": str(calls),
        "A7_PYTEST_WORKERS": "8",
    }

    no_zig = subprocess.run(
        ["bash", str(ROOT / "run_all_tests.sh"), "--no-zig", "--only", "pytest", "--timeout", "0"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert no_zig.returncode == 0, no_zig.stdout + no_zig.stderr
    assert calls.read_text(encoding="utf-8").splitlines() == [
        "run", "pytest", "--tb=short", "-q", "-n", "8", "-m", "not zig",
    ]

    fast = subprocess.run(
        ["bash", str(ROOT / "run_all_tests.sh"), "--fast", "--only", "pytest", "--timeout", "0"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert fast.returncode == 0, fast.stdout + fast.stderr
    assert calls.read_text(encoding="utf-8").splitlines() == [
        "run", "pytest", "--tb=short", "-q", "-n", "8", "-m", "not zig and not slow",
    ]

    skipped = subprocess.run(
        ["bash", str(ROOT / "run_all_tests.sh"), "--fast", "--only", "Examples E2E", "--timeout", "0"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert skipped.returncode == 2
    assert "SKIP: --fast" in skipped.stdout
    assert "no check ran" in skipped.stderr


def test_native_modules_are_excluded_from_non_zig_selection() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-m", "not zig"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    for native_module in (
        "test_examples_e2e.py::",
        "test_zig_backend_runtime.py::",
        "test_pipeline_native.py::",
    ):
        assert native_module not in proc.stdout


def test_shared_zig_cache_creates_missing_parent_directories(
    tmp_path: Path, monkeypatch
) -> None:
    import conftest

    nested = tmp_path / "missing-parent" / "zig-cache"
    monkeypatch.setenv("A7_TEST_ZIG_CACHE", str(nested))
    cache = conftest.shared_zig_cache()
    assert cache == nested
    assert (cache / "local").is_dir()
    assert (cache / "global").is_dir()
