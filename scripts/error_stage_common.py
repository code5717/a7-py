#!/usr/bin/env python3
"""Shared CLI error-stage audit helpers."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import os
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Optional


ROOT = Path(__file__).resolve().parent.parent
MAIN_PY = ROOT / "main.py"

ALL_MODES = ["compile", "tokens", "ast", "semantic", "pipeline", "doc"]
PARSE_MODES = ["compile", "ast", "semantic", "pipeline", "doc"]
SEMANTIC_MODES = ["compile", "semantic", "pipeline", "doc"]
CODEGEN_MODES = ["compile", "pipeline", "doc"]
FORMATS = ["human", "json"]


@dataclass
class AuditResult:
    scenario: str
    mode: str
    output_format: str
    passed: bool
    detail: str = ""


def run_cli(args: list[str], timeout: float = 60.0) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{ROOT}:{existing_pythonpath}" if existing_pythonpath else str(ROOT)
    try:
        return subprocess.run(
            [sys.executable, str(MAIN_PY), *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            env=env,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        return subprocess.CompletedProcess(
            args=exc.cmd,
            returncode=124,
            stdout=exc.stdout if isinstance(exc.stdout, str) else "",
            stderr=(
                (exc.stderr if isinstance(exc.stderr, str) else "")
                + f"\nCLI timed out after {timeout}s"
            ),
        )


def parse_json(stdout: str) -> tuple[bool, dict, str]:
    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError as exc:
        return False, {}, f"invalid JSON output: {exc}"
    return True, payload, ""


def ensure(cond: bool, msg: str) -> tuple[bool, str]:
    if cond:
        return True, ""
    return False, msg


def verify_error_common(
    proc: subprocess.CompletedProcess[str],
    *,
    expected_exit: int,
    output_format: str,
    expected_category: Optional[str] = None,
    must_contain: Optional[list[str]] = None,
    must_not_have_output_artifact: bool = False,
) -> tuple[bool, str]:
    if proc.returncode != expected_exit:
        return False, f"expected exit {expected_exit}, got {proc.returncode}"

    if output_format == "human":
        combined = (proc.stdout + proc.stderr).lower()
        for needle in (must_contain or []):
            if needle.lower() not in combined:
                return False, f"missing human text: '{needle}'"
        return True, ""

    ok, payload, err = parse_json(proc.stdout)
    if not ok:
        return False, err

    checks = [
        ensure(payload.get("schema_version") == "3.0", "schema_version != 3.0"),
        ensure(payload.get("status") == "error", "status != error"),
    ]
    for passed, message in checks:
        if not passed:
            return False, message

    if expected_category is not None:
        got_category = payload.get("error", {}).get("category")
        if got_category != expected_category:
            return False, f"expected category {expected_category}, got {got_category}"

    if must_not_have_output_artifact:
        artifacts = payload.get("artifacts", {})
        if "output_path" in artifacts:
            return False, "unexpected artifacts.output_path for failing compilation"

    details = payload.get("error", {}).get("details", [])
    if not details:
        return False, "missing error.details"
    first_detail = details[0]
    if "type" not in first_detail or "message" not in first_detail or "file" not in first_detail:
        return False, "error.details[0] missing type/message/file"

    return True, ""


def verify_success_common(
    proc: subprocess.CompletedProcess[str],
    *,
    output_format: str,
) -> tuple[bool, str]:
    if proc.returncode != 0:
        return False, f"expected success exit 0, got {proc.returncode}"

    if output_format == "json":
        ok, payload, err = parse_json(proc.stdout)
        if not ok:
            return False, err
        if payload.get("status") != "ok":
            return False, "status != ok"

    return True, ""


def build_stage_sources(tmp_dir: Path) -> dict[str, Path]:
    tokenize_error = tmp_dir / "tokenize_error.a7"
    tokenize_error.write_text(
        'io :: import "std/io"\nmain :: fn() {\n    io.println("Hello, World!)\n}\n',
        encoding="utf-8",
    )

    parse_error = tmp_dir / "parse_error.a7"
    parse_error.write_text(
        "main :: fn() {\n    x := (\n}\n",
        encoding="utf-8",
    )

    semantic_error = tmp_dir / "semantic_error.a7"
    semantic_error.write_text(
        'main :: fn() {\n    x: i32 = "hello"\n}\n',
        encoding="utf-8",
    )

    deferred_semantic_error = tmp_dir / "deferred_semantic_error.a7"
    deferred_semantic_error.write_text(
        "main :: fn() {\n    x: i32 = 1\n    defer del x\n}\n",
        encoding="utf-8",
    )

    ok_program = tmp_dir / "ok.a7"
    ok_program.write_text("main :: fn() {}\n", encoding="utf-8")

    return {
        "tokenize": tokenize_error,
        "parse": parse_error,
        "semantic": semantic_error,
        "deferred_semantic": deferred_semantic_error,
        "ok": ok_program,
    }


def _run_error_check(
    *,
    scenario: str,
    mode: str,
    output_format: str,
    args: list[str],
    expected_exit: int,
    expected_category: Optional[str],
    must_contain: Optional[list[str]],
    must_not_have_output_artifact: bool = False,
    extra_check: Optional[Callable[[subprocess.CompletedProcess[str]], Optional[str]]] = None,
) -> AuditResult:
    proc = run_cli(args)
    passed, detail = verify_error_common(
        proc,
        expected_exit=expected_exit,
        output_format=output_format,
        expected_category=expected_category,
        must_contain=must_contain,
        must_not_have_output_artifact=must_not_have_output_artifact,
    )
    if passed and extra_check is not None:
        err = extra_check(proc)
        if err is not None:
            passed = False
            detail = err
    return AuditResult(scenario, mode, output_format, passed, detail)


def _run_success_check(
    *,
    scenario: str,
    mode: str,
    output_format: str,
    args: list[str],
) -> AuditResult:
    proc = run_cli(args)
    passed, detail = verify_success_common(proc, output_format=output_format)
    return AuditResult(scenario, mode, output_format, passed, detail)


def _run_usage_check(ok_source: Path, out_path: Path) -> AuditResult:
    usage_proc = run_cli(["--mode", "tokens", "--output", str(out_path), str(ok_source)])
    passed = usage_proc.returncode == 2 and "--output is only valid" in usage_proc.stderr
    detail = "" if passed else "usage contract failed for --output with non-compile mode"
    return AuditResult("usage_error", "n/a", "human", passed, detail)


def _codegen_single_line_err(proc: subprocess.CompletedProcess[str]) -> Optional[str]:
    combined = (proc.stdout + proc.stderr).lower()
    if combined.count("unknown backend") != 1:
        return "expected single codegen error line in human output"
    return None


def _build_audit_tasks(
    *,
    sources: dict[str, Path],
    tmp_dir: Path,
    selected_modes: list[str],
    selected_formats: list[str],
) -> list[Callable[[], AuditResult]]:
    tasks: list[Callable[[], AuditResult]] = []

    for output_format in selected_formats:
        fmt_args = ["--format", "json"] if output_format == "json" else []
        is_json = output_format == "json"

        for mode in selected_modes:
            tasks.append(
                lambda m=mode, fmt=output_format, fa=fmt_args, ij=is_json: _run_error_check(
                    scenario="tokenize_error",
                    mode=m,
                    output_format=fmt,
                    args=["--mode", m, *fa, str(sources["tokenize"])],
                    expected_exit=4,
                    expected_category="tokenize" if ij else None,
                    must_contain=["string is not closed", "hint"] if not ij else None,
                    must_not_have_output_artifact=(m == "compile" and ij),
                )
            )

        for mode in selected_modes:
            if mode not in PARSE_MODES:
                continue
            tasks.append(
                lambda m=mode, fmt=output_format, fa=fmt_args, ij=is_json: _run_error_check(
                    scenario="parse_error",
                    mode=m,
                    output_format=fmt,
                    args=["--mode", m, *fa, str(sources["parse"])],
                    expected_exit=5,
                    expected_category="parse" if ij else None,
                    must_contain=["expected expression"] if not ij else None,
                    must_not_have_output_artifact=(m == "compile" and ij),
                )
            )

        if "tokens" in selected_modes:
            tasks.append(
                lambda fmt=output_format, fa=fmt_args: _run_success_check(
                    scenario="tokens_mode_skips_parse",
                    mode="tokens",
                    output_format=fmt,
                    args=["--mode", "tokens", *fa, str(sources["parse"])],
                )
            )

        for mode in selected_modes:
            if mode not in SEMANTIC_MODES:
                continue
            tasks.append(
                lambda m=mode, fmt=output_format, fa=fmt_args, ij=is_json: _run_error_check(
                    scenario="semantic_error",
                    mode=m,
                    output_format=fmt,
                    args=["--mode", m, *fa, str(sources["semantic"])],
                    expected_exit=6,
                    expected_category="semantic" if ij else None,
                    must_contain=["type mismatch", "hint"] if not ij else None,
                    must_not_have_output_artifact=(m == "compile" and ij),
                )
            )

        for mode in selected_modes:
            if mode not in SEMANTIC_MODES:
                continue
            tasks.append(
                lambda m=mode, fmt=output_format, fa=fmt_args, ij=is_json: _run_error_check(
                    scenario="deferred_semantic_error",
                    mode=m,
                    output_format=fmt,
                    args=["--mode", m, *fa, str(sources["deferred_semantic"])],
                    expected_exit=6,
                    expected_category="semantic" if ij else None,
                    must_contain=["reference"] if not ij else None,
                    must_not_have_output_artifact=(m == "compile" and ij),
                )
            )

        if "ast" in selected_modes:
            tasks.append(
                lambda fmt=output_format, fa=fmt_args: _run_success_check(
                    scenario="ast_mode_skips_semantic",
                    mode="ast",
                    output_format=fmt,
                    args=["--mode", "ast", *fa, str(sources["semantic"])],
                )
            )

        for mode in selected_modes:
            if mode not in CODEGEN_MODES:
                continue
            tasks.append(
                lambda m=mode, fmt=output_format, fa=fmt_args, ij=is_json: _run_error_check(
                    scenario="codegen_error",
                    mode=m,
                    output_format=fmt,
                    args=["--mode", m, "--backend", "nope", *fa, str(sources["ok"])],
                    expected_exit=7,
                    expected_category="codegen" if ij else None,
                    must_contain=["unknown backend"] if not ij else None,
                    must_not_have_output_artifact=(m == "compile" and ij),
                    extra_check=_codegen_single_line_err if not ij else None,
                )
            )

        missing = tmp_dir / "missing_file.a7"
        for mode in selected_modes:
            tasks.append(
                lambda m=mode, fmt=output_format, fa=fmt_args, ij=is_json, mp=missing: _run_error_check(
                    scenario="io_error",
                    mode=m,
                    output_format=fmt,
                    args=["--mode", m, *fa, str(mp)],
                    expected_exit=3,
                    expected_category="io" if ij else None,
                    must_contain=["input file not found"] if not ij else None,
                )
            )

    tasks.append(lambda: _run_usage_check(sources["ok"], tmp_dir / "out.zig"))
    return tasks


def run_audit_with_sources(
    *,
    sources: dict[str, Path],
    tmp_dir: Path,
    selected_modes: list[str],
    selected_formats: list[str],
    jobs: int | None = None,
) -> list[AuditResult]:
    tasks = _build_audit_tasks(
        sources=sources,
        tmp_dir=tmp_dir,
        selected_modes=selected_modes,
        selected_formats=selected_formats,
    )
    if jobs is None or jobs <= 0:
        worker_count = max(1, min(8, os.cpu_count() or 1))
    else:
        worker_count = min(8, jobs)

    if worker_count == 1:
        return [task() for task in tasks]

    with ThreadPoolExecutor(max_workers=worker_count) as pool:
        return list(pool.map(lambda fn: fn(), tasks))


def audit_payload(results: list[AuditResult]) -> dict[str, object]:
    return {
        "ok": all(r.passed for r in results),
        "passed": sum(1 for r in results if r.passed),
        "total": len(results),
        "results": [asdict(r) for r in results],
    }
