#!/usr/bin/env python3
"""Verify A7 example, bench, and library sources compile cleanly without Zig."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from a7.compile import A7Compiler  # noqa: E402


@dataclass
class SourceCheckResult:
    path: str
    is_library: bool
    ok: bool
    exit_code: int
    error: str = ""


def collect_source_targets(root: Path = ROOT) -> list[tuple[Path, bool]]:
    """Return ordered `(source_path, is_library)` targets to compile-check."""
    targets: list[tuple[Path, bool]] = []
    for example in sorted((root / "examples").glob("*.a7")):
        if example.is_file():
            targets.append((example, False))
    for bench in sorted((root / "bench").glob("*.a7")):
        if bench.is_file():
            targets.append((bench, False))
    modules_dir = root / "examples" / "modules"
    if modules_dir.is_dir():
        for module_file in sorted(modules_dir.glob("*.a7")):
            if module_file.is_file():
                targets.append((module_file, True))
    return targets


def _format_failure(result) -> str:
    if result.failure is None:
        return f"exit code {result.exit_code}"
    parts = [result.failure.message]
    parts.extend(str(detail.get("message", "")) for detail in result.failure.details)
    return "; ".join(part for part in parts if part)


def check_sources(root: Path = ROOT) -> list[SourceCheckResult]:
    """Compile all repo source targets to temp Zig outputs without invoking Zig."""
    targets = collect_source_targets(root)
    results: list[SourceCheckResult] = []
    if not targets:
        return results

    with tempfile.TemporaryDirectory(prefix="a7-source-check-") as tmp:
        out_dir = Path(tmp)
        for index, (source, is_library) in enumerate(targets):
            rel = source.relative_to(root).as_posix()
            out_path = out_dir / f"{index:03d}_{source.stem}.zig"
            compiler = A7Compiler(build_profile="debug", is_library=is_library)
            compiled = compiler.compile_file_detailed(str(source), str(out_path))
            error = "" if compiled.ok else _format_failure(compiled)
            results.append(
                SourceCheckResult(
                    path=rel,
                    is_library=is_library,
                    ok=compiled.ok,
                    exit_code=int(compiled.exit_code),
                    error=error,
                )
            )
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--json-report",
        default="",
        help="Optional path to write JSON report",
    )
    args = parser.parse_args()

    results = check_sources(ROOT)
    if not results:
        print("No source targets found to check", file=sys.stderr)
        return 2

    passed = sum(1 for item in results if item.ok)
    total = len(results)
    print(f"Source compile check: {passed}/{total} ok")

    failures = [item for item in results if not item.ok]
    if failures:
        print("\nFailures:")
        for item in failures:
            kind = "lib" if item.is_library else "bin"
            print(f"- {item.path} ({kind}, exit {item.exit_code}): {item.error}")

    if args.json_report:
        report_path = Path(args.json_report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "ok": passed == total,
            "passed": passed,
            "total": total,
            "results": [asdict(item) for item in results],
        }
        report_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
