"""Verify docs/ERROR_CATALOG.md stays in 1:1 sync with compiler error enums and exit codes."""

from __future__ import annotations

import re
from pathlib import Path

from a7.compile import ExitCode
from a7.errors import SemanticErrorType, TokenizerErrorType, TypeCheckError, TypeErrorType
from a7.proof_discharge import SafetyError

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "docs" / "ERROR_CATALOG.md"


def _section(text: str, heading: str) -> str:
    marker = f"## {heading}"
    assert marker in text, f"Missing section {marker!r} in {CATALOG_PATH}"
    after = text.split(marker, 1)[1]
    next_heading = after.find("\n## ")
    return after if next_heading == -1 else after[:next_heading]


def _table_first_column_codes(section_text: str) -> list[str]:
    codes: list[str] = []
    for line in section_text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("| `"):
            continue
        match = re.match(r"^\|\s*`([^`]+)`\s*\|", stripped)
        if match:
            codes.append(match.group(1))
    return codes


def test_error_catalog_enums_match_code_one_to_one():
    text = CATALOG_PATH.read_text(encoding="utf-8")

    expected_sections = [
        ("Tokenizer", TokenizerErrorType),
        ("Semantic", SemanticErrorType),
        ("Type check", TypeErrorType),
    ]
    for heading, enum_cls in expected_sections:
        documented = _table_first_column_codes(_section(text, heading))
        assert len(documented) == len(set(documented)), f"Duplicate codes in {heading} table"
        expected = {member.value for member in enum_cls}
        assert set(documented) == expected, (
            f"{heading} catalog drift: "
            f"missing={sorted(expected - set(documented))}, "
            f"extra={sorted(set(documented) - expected)}"
        )

    tok_count = len(TokenizerErrorType)
    sem_count = len(SemanticErrorType)
    typ_count = len(TypeErrorType)
    total = tok_count + sem_count + typ_count
    preamble = text.split("\n## ", 1)[0]
    assert (
        f"{tok_count} tokenizer + {sem_count} semantic + {typ_count} type = {total} enum codes"
        in preamble
    )


def test_error_catalog_exit_codes_match_compile_exit_enum():
    text = CATALOG_PATH.read_text(encoding="utf-8")
    preamble = text.split("\n## ", 1)[0]
    documented_exits: dict[int, str] = {}
    for line in preamble.splitlines():
        match = re.match(r"^\|\s*([a-z]+)\s*\|\s*(\d+)\s*\|", line.strip())
        if match:
            stage, code = match.group(1), int(match.group(2))
            documented_exits[code] = stage

    expected_nonzero = {int(code) for code in ExitCode if int(code) != 0}
    assert set(documented_exits) == expected_nonzero, (
        f"ExitCode drift: missing={sorted(expected_nonzero - set(documented_exits))}, "
        f"extra={sorted(set(documented_exits) - expected_nonzero)}"
    )
    assert documented_exits[int(ExitCode.USAGE)] == "usage"
    assert documented_exits[int(ExitCode.IO)] == "io"
    assert documented_exits[int(ExitCode.TOKENIZE)] == "tokenize"
    assert documented_exits[int(ExitCode.PARSE)] == "parse"
    assert documented_exits[int(ExitCode.SEMANTIC)] == "semantic"
    assert documented_exits[int(ExitCode.CODEGEN)] == "codegen"
    assert documented_exits[int(ExitCode.INTERNAL)] == "internal"


def test_error_catalog_documents_safety_error():
    assert issubclass(SafetyError, TypeCheckError)
    text = CATALOG_PATH.read_text(encoding="utf-8")
    preamble = text.split("\n## ", 1)[0]
    assert "`SafetyError`" in preamble
    assert "a7/proof_discharge.py" in preamble

    adhoc = _section(text, "Ad-hoc rows")
    assert "`SafetyError`" in adhoc
    assert "semantic:6" in adhoc
