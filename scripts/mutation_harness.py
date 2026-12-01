"""Mutation harness: proof that the suite would notice a broken compiler.

A large green suite proves nothing on its own. An earlier audit of this project
ran two mutants and found that replacing `classify_cast` with a constant left
2508 of 2587 tests passing, and making `get_binary_precedence` a constant — so
that `1 + 2 * 3` parses as `(1 + 2) * 3` — left 2571 of 2594 passing. Only
four tests noticed the second one.

This module defines the check that closes that gap. Each mutant is a real,
named defect with a known correct answer. For each one the harness asks a
narrow question: is there a test that fails when the defect is present?

A mutant is CATCHED when the full suite reports at least one failure with the
mutant applied. It is SURVIVED when the suite is still green, which is the
finding that matters: a surviving mutant means the suite does not test that
part of the compiler, whatever its test count.

Run it directly to see the current standing:

    uv run python scripts/mutation_harness.py --list
    uv run python scripts/mutation_harness.py --check

The default is `--list`, which only reports. `--check` mutates the working tree
and therefore refuses to run unless the tree is clean or `--allow-dirty` is
passed; it always restores what it changed.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Mutant:
    """One named defect, injected by a textual substitution."""

    name: str
    file: str
    original: str
    replacement: str
    defect: str
    caught_by: str
    is_control: bool = False

    def apply(self) -> None:
        path = ROOT / self.file
        text = path.read_text(encoding="utf-8")
        if self.original not in text:
            raise SystemExit(
                f"mutant {self.name!r} is stale: {self.file} no longer contains\n"
                f"  {self.original!r}\n"
                "Update the mutant in scripts/mutation_harness.py to match the tree."
            )
        path.write_text(text.replace(self.original, self.replacement, 1), encoding="utf-8")

    def revert(self) -> None:
        path = ROOT / self.file
        path.write_text(
            path.read_text(encoding="utf-8").replace(self.replacement, self.original, 1),
            encoding="utf-8",
        )


MUTANTS: list[Mutant] = [
    Mutant(
        name="classify-constant",
        file="a7/cast_classifier.py",
        original='if source.kind is TypeKind.UNKNOWN or target.kind is TypeKind.UNKNOWN:\n        return CastDecision(CastClass.FORBIDDEN, "unknown source or target type")',
        replacement='if True:\n        return CastDecision(CastClass.FORBIDDEN, "MUTANT: every cast forbidden")',
        defect=(
            "classify_cast ignores its inputs and always returns FORBIDDEN, so no cast "
            "is ever approved. The prior audit measured 2508 of 2587 tests still passing."
        ),
        caught_by="the cast matrix and the narrowing-cast pipeline tests",
    ),
    Mutant(
        name="precedence-constant",
        file="a7/ast_nodes.py",
        original="    return precedence.get(op, 0)",
        replacement="    return 7  # MUTANT: every operator at one level",
        defect=(
            "get_binary_precedence collapses the operator table, so 1 + 2 * 3 parses as "
            "(1 + 2) * 3. The prior audit measured 2571 of 2594 tests still passing."
        ),
        caught_by="test_parser_basic.py's precedence shape assertion and the golden runs",
    ),
    Mutant(
        name="exact-div-always-truncates",
        file="a7/exact_constants.py",
        original=(
            "                truncated=_integer('div',abs(a),abs(c),budget)\n"
            "                if (a<0)!=(c<0):truncated=-truncated"
        ),
        replacement="                truncated=a//c  # MUTANT: floor, not truncate toward zero",
        defect=(
            "the exact-constant folder floors an integer division instead of "
            "truncating toward zero, so -7 / 2 becomes -4."
        ),
        caught_by="tests that fold negative integer division in constant or float contexts",
    ),
    Mutant(
        name="divisor-proof-always-passes",
        file="a7/passes/safety.py",
        original="        if fact.nonzero or (fact.interval and fact.interval.is_nonzero()):",
        replacement="        if True:  # MUTANT: skip nonzero divisor proof",
        defect=(
            "_prove_nonzero_divisor approves every division and modulo divisor without checking "
            "nonzero or interval facts."
        ),
        caught_by="safety pass and audit tests rejecting unguarded division by zero",
    ),
    Mutant(
        name="bare-return-nonvoid-ignored",
        file="a7/passes/type_checker.py",
        original=(
            "        if node.value is None:\n"
            "            if expected is not None:\n"
            "                self.add_type_error(\n"
            "                    TypeErrorType.RETURN_TYPE_MISMATCH,"
        ),
        replacement=(
            "        if node.value is None:\n"
            "            if False:  # MUTANT: ignore bare ret in non-void function\n"
            "                self.add_type_error(\n"
            "                    TypeErrorType.RETURN_TYPE_MISMATCH,"
        ),
        defect="visit_return_stmt silently accepts bare `ret` inside non-void functions.",
        caught_by="type checker and semantic tests checking return type mismatches",
    ),
    Mutant(
        name="safety-never-invalidates",
        file="a7/passes/safety.py",
        original="    def _visit_stmt(self, node: ASTNode) -> None:",
        replacement="    def _visit_stmt(self, node: ASTNode) -> None:  # MUTANT: control",
        defect=(
            "A marker mutant. If this alone causes failures the safety pass is coupled "
            "to something it should not be, which is itself worth knowing. It is "
            "expected NOT to change behaviour, and is listed so the harness has a "
            "control: a mutant that changes nothing and is reported as caught is a bug "
            "in the harness."
        ),
        caught_by="nothing; this is the control",
        is_control=True,
    ),
]


def validate_mutants(mutants: list[Mutant] | None = None) -> list[str]:
    """Read-only check that every mutant file exists and target matches uniquely once."""
    errors: list[str] = []
    for mutant in mutants if mutants is not None else MUTANTS:
        path = ROOT / mutant.file
        if not path.is_file():
            errors.append(f"{mutant.name}: missing target file {mutant.file}")
            continue
        text = path.read_text(encoding="utf-8")
        hits = text.count(mutant.original)
        if hits == 0:
            errors.append(f"{mutant.name}: stale target in {mutant.file} (0 matches)")
        elif hits > 1:
            errors.append(f"{mutant.name}: ambiguous target in {mutant.file} ({hits} matches)")
    return errors


def run_suite(*, workers: int = 4, no_zig: bool = False) -> tuple[bool, str]:
    """Run pytest once with bounded parallelism. Returns `(failed, tail of output)`.

    `FORCE_COLOR` is cleared so the diagnostic assertions in
    `test_tokenizer_errors.py` behave the same way they do under the gate.
    """
    env = dict(os.environ)
    env.pop("FORCE_COLOR", None)
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "-x",
        "-n",
        str(workers),
        "-p",
        "no:randomly",
        "--tb=line",
    ]
    if no_zig:
        cmd.extend(["-m", "not zig and not slow"])
    process = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, env=env)
    return process.returncode != 0, (process.stdout + process.stderr)[-4000:]


def describe(mutant: Mutant) -> str:
    role = " (control)" if mutant.is_control else ""
    return (
        f"{mutant.name}{role}\n"
        f"  file      {mutant.file}\n"
        f"  defect    {mutant.defect}\n"
        f"  caught by {mutant.caught_by}\n"
    )


def list_mutants() -> int:
    print(f"{len(MUTANTS)} named mutants.\n")
    for mutant in MUTANTS:
        print(describe(mutant))
    print(
        "Run with --check to apply each one and confirm the suite notices, or --validate\n"
        "to verify every target snippet still matches the working tree.\n"
        "The control mutant (safety-never-invalidates) changes no behaviour and\n"
        "is expected to survive; a suite that reports it as caught is misreporting."
    )
    return 0


def check_mutants(allow_dirty: bool, *, workers: int = 4, no_zig: bool = False) -> int:
    if workers < 1 or workers > 8:
        print(f"--workers must be between 1 and 8, got {workers}", file=sys.stderr)
        return 2

    if not allow_dirty:
        git = shutil.which("git")
        if git is None:
            print("git is required to check the working tree.", file=sys.stderr)
            return 2
        status = subprocess.run(
            [git, "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True
        )
        if status.returncode != 0:
            print(f"Cannot check the working tree: {status.stderr.strip()}", file=sys.stderr)
            return 2
        if status.stdout.strip():
            print("Working tree is not clean. The harness edits files in place.")
            print("Commit or stash first, or pass --allow-dirty.")
            return 2

    target_errors = validate_mutants()
    if target_errors:
        for err in target_errors:
            print(err, file=sys.stderr)
        return 2

    survivors: list[str] = []
    unexpected_control: list[str] = []
    for mutant in MUTANTS:
        print(f"--- {mutant.name}")
        backup = ROOT / mutant.file
        shutil.copy2(backup, backup.with_suffix(backup.suffix + ".mutantbak"))
        try:
            mutant.apply()
            failed, _tail = run_suite(workers=workers, no_zig=no_zig)
        finally:
            shutil.move(str(backup.with_suffix(backup.suffix + ".mutantbak")), str(backup))
        if mutant.is_control:
            if not failed:
                print("    SURVIVED (expected control)")
            else:
                print("    CAUGHT (unexpected control failure)")
                unexpected_control.append(mutant.name)
        elif failed:
            print("    CAUGHT - the suite failed with the mutant applied")
        else:
            print("    SURVIVED - the suite was still green")
            survivors.append(mutant.name)

    print()
    if survivors:
        print("Survivors (the suite does not test this):")
        for name in survivors:
            print(f"  - {name}")
    if unexpected_control:
        print("Control failures (harness or test coupling defect):")
        for name in unexpected_control:
            print(f"  - {name}")
    return 1 if (survivors or unexpected_control) else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="describe the mutants and exit")
    parser.add_argument("--validate", action="store_true", help="verify targets without editing files")
    parser.add_argument("--check", action="store_true", help="apply each mutant and confirm detection")
    parser.add_argument("--allow-dirty", action="store_true", help="run --check with uncommitted changes")
    parser.add_argument("--workers", type=int, default=4, help="pytest worker count (1..8)")
    parser.add_argument("--no-zig", action="store_true", help="filter pytest with -m 'not zig and not slow'")
    args = parser.parse_args()
    if args.validate:
        errors = validate_mutants()
        if errors:
            for err in errors:
                print(err, file=sys.stderr)
            return 1
        print(f"mutation-targets: {len(MUTANTS)}/{len(MUTANTS)} valid")
        return 0
    if args.check:
        return check_mutants(args.allow_dirty, workers=args.workers, no_zig=args.no_zig)
    return list_mutants()


if __name__ == "__main__":
    raise SystemExit(main())
