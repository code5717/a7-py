"""Pin user-facing docs so cut forms are not described as runnable.

Observable claim: README, SPEC, STATUS, and site coverage agree that user
variadics, multi-declaration/destructuring, and multi-return are cut. This
does not re-test compiler exits (see test_surface_cut_parsed_only.py).
"""

from __future__ import annotations

import re
from pathlib import Path

from a7.cli import QUALIFICATION_TARGET, ZIG_VERSION as CLI_ZIG_VERSION
from a7.tokens import Tokenizer, TokenType

ROOT = Path(__file__).resolve().parents[1]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_readme_names_cut_surface():
    text = _read("README.md")
    assert "cut" in text.lower()
    assert "variadic" in text.lower()
    assert "destructuring" in text.lower()
    assert "multi-return" in text.lower()
    # Must not advertise cut forms as planned runnable syntax.
    assert "variadic runtime lowering" not in text.lower()


def test_spec_preamble_and_variadic_section_say_cut():
    text = _read("docs/SPEC.md")
    assert "Sections marked cut" in text or "marked cut," in text
    assert "### 6.6 Variadic Functions" in text
    section = text.split("### 6.6 Variadic Functions", 1)[1].split("\n---", 1)[0]
    assert "Cut from the current language surface" in section
    assert "parsed and partially" not in section.lower()


def test_status_records_cut_exits():
    text = _read("docs/STATUS.md")
    assert "are cut from the runnable surface" in text
    assert "semantic exit 6" in text
    assert "parse exit 5" in text
    assert "P-STD-collections-scope" in text
    assert "P-MEM-mechanism-selection" in text
    assert "does not rewrite `a7/safety.py`" in text


def test_coverage_matrix_matches_cut_qualifications():
    text = _read("site/docs/coverage.md")
    assert "Cut: declarations parse then fail at semantic exit 6" in text
    assert "Cut: multi-return and destructuring fail at parse exit 5" in text
    assert "Cut: user variadic parameters fail at semantic exit 6" in text
    assert "user variadic runtime lowering is unavailable" not in text


def _top_level_commas(expr: str) -> bool:
    depth = 0
    for ch in expr:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0:
            return True
    return False


def test_examples_avoid_cut_spellings():
    forbidden_snippets = (
        ": ..",
        ", :=",
    )
    for path in sorted((ROOT / "examples").glob("*.a7")):
        source = path.read_text(encoding="utf-8")
        for snippet in forbidden_snippets:
            assert snippet not in source, f"{path.name} contains cut spelling {snippet!r}"
        for line in source.splitlines():
            stripped = line.split("//", 1)[0].strip()
            if stripped.startswith("ret ") and _top_level_commas(stripped[4:]):
                raise AssertionError(f"{path.name} has multi-value ret: {stripped}")


def test_examples_and_bench_avoid_forbidden_reference_and_heap_array_syntax():
    source_paths = sorted(
        list((ROOT / "examples").glob("*.a7"))
        + list((ROOT / "examples" / "modules").glob("*.a7"))
        + list((ROOT / "bench").glob("*.a7"))
    )
    assert source_paths, "Expected .a7 files under examples/ and bench/"

    violations: list[str] = []
    for path in source_paths:
        tokens = Tokenizer(path.read_text(encoding="utf-8"), str(path)).tokenize()
        for index, token in enumerate(tokens[:-1]):
            next_token = tokens[index + 1]
            if (
                token.type == TokenType.DOT
                and next_token.type == TokenType.IDENTIFIER
                and next_token.value in {"adr", "val"}
            ):
                rel = path.relative_to(ROOT)
                violations.append(f"{rel}:{token.line}: forbidden '.{next_token.value}' syntax")
            elif token.type == TokenType.NEW and next_token.type == TokenType.LEFT_BRACKET:
                rel = path.relative_to(ROOT)
                violations.append(f"{rel}:{token.line}: forbidden 'new [' heap fixed-array syntax")

    assert violations == [], "\n".join(violations)


def test_zig_version_parity_across_code_ci_and_docs():
    toolchain_text = _read("scripts/zig_toolchain.py")
    toolchain_match = re.search(r'EXPECTED_ZIG_VERSION\s*=\s*"([^"]+)"', toolchain_text)
    assert toolchain_match is not None, "EXPECTED_ZIG_VERSION missing in scripts/zig_toolchain.py"
    toolchain_version = toolchain_match.group(1)

    release_yml_text = _read(".github/workflows/release.yml")
    release_yml_match = re.search(r'ZIG_VERSION:\s*"([^"]+)"', release_yml_text)
    assert release_yml_match is not None, "ZIG_VERSION missing in .github/workflows/release.yml"
    release_yml_version = release_yml_match.group(1)

    assert CLI_ZIG_VERSION == toolchain_version == release_yml_version, (
        f"Zig version mismatch: cli={CLI_ZIG_VERSION!r}, "
        f"zig_toolchain={toolchain_version!r}, release.yml={release_yml_version!r}"
    )
    assert f"Zig {CLI_ZIG_VERSION}" in QUALIFICATION_TARGET
    assert f"Zig {CLI_ZIG_VERSION}" in _read("README.md")
    assert f"Zig {CLI_ZIG_VERSION}" in _read("docs/RELEASE.md")


def test_backticked_compiler_and_script_paths_exist():
    path_pattern = re.compile(r"`((?:a7|scripts)/[A-Za-z0-9_./-]+\.py)`")
    docs = (
        "AGENTS.md",
        "CLAUDE.md",
        "docs/ARCHITECTURE.md",
        "docs/RELEASE.md",
    )
    missing: list[str] = []
    checked_count = 0
    for doc in docs:
        for lineno, line in enumerate(_read(doc).splitlines(), 1):
            for match in path_pattern.finditer(line):
                rel_path = match.group(1)
                checked_count += 1
                if not (ROOT / rel_path).is_file():
                    missing.append(f"{doc}:{lineno}: `{rel_path}` does not exist")

    assert checked_count > 0, "Expected backticked a7/*.py or scripts/*.py references in docs"
    assert missing == [], "\n".join(missing)
