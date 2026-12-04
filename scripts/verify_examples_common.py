"""Shared end-to-end Zig verifier utilities for A7 example programs."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import difflib
import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from zig_toolchain import (  # noqa: E402
    default_jobs,
    open_zig_cache,
    require_zig,
    validate_jobs,
    zig_cache_args,
)


ROOT = Path(__file__).resolve().parent.parent
MAIN_PY = ROOT / "main.py"


@dataclass
class ExampleResult:
    name: str
    compile_ok: bool = False
    ast_ok: bool = False
    build_ok: bool = False
    run_ok: bool = False
    output_match: bool = False
    output_path: Optional[str] = None
    error: str = ""
    diff: str = ""

    @property
    def ok(self) -> bool:
        return (
            self.compile_ok
            and self.ast_ok
            and self.build_ok
            and self.run_ok
            and self.output_match
        )


def run_cmd(
    cmd: list[str],
    *,
    cwd: Path,
    timeout: Optional[float] = 300.0,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=cwd,
        text=True,
        capture_output=True,
        timeout=timeout,
    )


def normalize_output(raw: str) -> str:
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.split("\n")]
    if lines and lines[-1] == "":
        lines = lines[:-1]
    if not lines:
        return ""
    return "\n".join(lines) + "\n"


def first_error_text(proc: subprocess.CompletedProcess[str]) -> str:
    output = (proc.stderr or proc.stdout or "").strip()
    if not output:
        return "command failed without output"
    lines = output.splitlines()
    return "\n".join(lines[:10])


def _run_and_compare_golden(
    bin_out: Path,
    fixture_path: Path,
    timeout: float,
    update_golden: bool,
    result: ExampleResult,
) -> ExampleResult:
    try:
        run_proc = subprocess.run(
            [str(bin_out)],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        result.error = f"binary timed out after {timeout:.1f}s"
        return result

    if run_proc.returncode != 0:
        captured = (run_proc.stdout or "").strip()
        if captured:
            captured = "\n".join(captured.splitlines()[:10])
        else:
            captured = f"exit code {run_proc.returncode}"
        result.error = f"binary exited non-zero:\n{captured}"
        return result

    result.run_ok = True
    actual = normalize_output(run_proc.stdout or "")
    result.output_path = str(fixture_path)

    if update_golden:
        fixture_path.parent.mkdir(parents=True, exist_ok=True)
        fixture_path.write_text(actual, encoding="utf-8")
        result.output_match = True
        return result

    if not fixture_path.exists():
        result.error = f"missing golden fixture: {fixture_path}"
        return result

    expected = fixture_path.read_text(encoding="utf-8")
    if actual == expected:
        result.output_match = True
        return result

    result.error = "runtime output mismatch"
    result.diff = "".join(
        difflib.unified_diff(
            expected.splitlines(keepends=True),
            actual.splitlines(keepends=True),
            fromfile=f"expected/{fixture_path.name}",
            tofile=f"actual/{fixture_path.name}",
            n=3,
        )
    )
    return result


def verify_example(
    example: Path,
    fixtures_dir: Path,
    build_dir: Path,
    timeout: float,
    update_golden: bool,
    *,
    zig_bin: str = "zig",
    cache_dir: Optional[Path] = None,
) -> ExampleResult:
    result = ExampleResult(name=example.stem)
    generated_out = build_dir / f"{example.stem}.zig"
    bin_out = build_dir / example.stem

    compile_cmd = [sys.executable, str(MAIN_PY), str(example), "-o", str(generated_out)]
    try:
        compile_proc = run_cmd(compile_cmd, cwd=ROOT, timeout=60.0)
    except subprocess.TimeoutExpired:
        result.error = "compile timed out after 60.0s"
        return result
    if compile_proc.returncode != 0:
        result.error = f"compile failed:\n{first_error_text(compile_proc)}"
        return result
    result.compile_ok = True

    try:
        ast_proc = run_cmd([zig_bin, "ast-check", str(generated_out)], cwd=ROOT, timeout=60.0)
    except subprocess.TimeoutExpired:
        result.error = "zig ast-check timed out after 60.0s"
        return result
    if ast_proc.returncode != 0:
        result.error = f"zig ast-check failed:\n{first_error_text(ast_proc)}"
        return result
    result.ast_ok = True

    cache_flags = zig_cache_args(cache_dir) if cache_dir is not None else []
    build_cmd = [
        zig_bin,
        "build-exe",
        str(generated_out),
        *cache_flags,
        f"-femit-bin={bin_out}",
    ]
    try:
        build_proc = run_cmd(build_cmd, cwd=ROOT, timeout=300.0)
    except subprocess.TimeoutExpired:
        result.error = "zig build timed out after 300.0s"
        return result
    if build_proc.returncode != 0:
        result.error = f"zig build failed:\n{first_error_text(build_proc)}"
        return result
    result.build_ok = True

    fixture_path = fixtures_dir / f"{example.stem}.out"
    return _run_and_compare_golden(bin_out, fixture_path, timeout, update_golden, result)


def find_examples(examples_dir: Path) -> list[Path]:
    return sorted(path for path in examples_dir.glob("*.a7") if path.is_file())


def summarize(results: list[ExampleResult]) -> tuple[int, int]:
    total = len(results)
    passed = sum(1 for item in results if item.ok)
    print(f"Examples verified: {passed}/{total}")

    failed = [item for item in results if not item.ok]
    if failed:
        print("\nFailures:")
        for item in failed:
            print(f"- {item.name}: {item.error}")
            if item.diff:
                print(item.diff)

    return passed, total


def report_payload(
    results: list[ExampleResult],
    passed: int,
    total: int,
) -> dict[str, object]:
    return {
        "passed": passed,
        "total": total,
        "ok": passed == total,
        "results": [asdict(item) for item in results],
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Verify examples end-to-end (zig)")
    parser.add_argument(
        "--examples-dir",
        default=str(ROOT / "examples"),
        help="Directory containing .a7 examples",
    )
    parser.add_argument(
        "--fixtures-dir",
        default=str(ROOT / "test" / "fixtures" / "golden_outputs"),
        help="Directory containing expected outputs",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=2.0,
        help="Per-binary runtime timeout in seconds",
    )
    parser.add_argument(
        "--update-golden",
        action="store_true",
        help="Write current outputs into golden fixtures",
    )
    parser.add_argument(
        "--json-report",
        default="",
        help="Optional path to write a JSON report",
    )
    parser.add_argument(
        "--jobs",
        type=int,
        default=default_jobs(),
        help="Parallel verification workers (1..8)",
    )
    return parser.parse_args()


def run_zig_verification() -> int:
    args = _parse_args()
    try:
        jobs = validate_jobs(args.jobs)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    zig_bin, zig_err = require_zig()
    if zig_bin is None:
        print(zig_err, file=sys.stderr)
        return 2

    examples_dir = Path(args.examples_dir).resolve()
    fixtures_dir = Path(args.fixtures_dir).resolve()

    examples = find_examples(examples_dir)
    if not examples:
        print(f"No examples found in {examples_dir}", file=sys.stderr)
        return 2

    cache_dir, managed_cache = open_zig_cache()
    try:
        with tempfile.TemporaryDirectory(prefix="a7-e2e-") as tmp:
            build_dir = Path(tmp)
            if jobs == 1:
                results = [
                    verify_example(
                        example=example,
                        fixtures_dir=fixtures_dir,
                        build_dir=build_dir,
                        timeout=args.timeout,
                        update_golden=args.update_golden,
                        zig_bin=zig_bin,
                        cache_dir=cache_dir,
                    )
                    for example in examples
                ]
            else:
                with ThreadPoolExecutor(max_workers=jobs) as pool:
                    results = list(
                        pool.map(
                            lambda ex: verify_example(
                                example=ex,
                                fixtures_dir=fixtures_dir,
                                build_dir=build_dir,
                                timeout=args.timeout,
                                update_golden=args.update_golden,
                                zig_bin=zig_bin,
                                cache_dir=cache_dir,
                            ),
                            examples,
                        )
                    )
    finally:
        if managed_cache:
            shutil.rmtree(cache_dir, ignore_errors=True)

    passed, total = summarize(results)

    if args.json_report:
        payload = report_payload(results, passed, total)
        report_path = Path(args.json_report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    return 0 if passed == total else 1
