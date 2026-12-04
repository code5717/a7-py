#!/usr/bin/env python3
"""Docs and Python comment style checker for repository content."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import sys
import tokenize


@dataclass
class Finding:
    path: Path
    line_no: int
    rule: str
    snippet: str


BANNED_PHRASES = {
    "hype phrase": [
        re.compile(r"\bdive into\b", re.IGNORECASE),
        re.compile(r"\bunleash\b", re.IGNORECASE),
        re.compile(r"\bgame\s*changing\b", re.IGNORECASE),
    ],
    "journey phrase": [
        re.compile(r"\blet us take a look\b", re.IGNORECASE),
        re.compile(r"\bjoin me\b", re.IGNORECASE),
    ],
    "sentence-edge filler": [
        re.compile(r"^\s*(basically|clearly|interestingly)\b", re.IGNORECASE),
        re.compile(r"\b(basically|clearly|interestingly)[.!?]\s*$", re.IGNORECASE),
    ],
    "redundant structure": [
        re.compile(r"\band also\b", re.IGNORECASE),
    ],
    "agent-slop": [
        re.compile(r"\bit is worth noting\b", re.IGNORECASE),
        re.compile(r"\bin order to\b", re.IGNORECASE),
        re.compile(r"\bleverage\b", re.IGNORECASE),
        re.compile(r"\brobust\b", re.IGNORECASE),
        re.compile(r"\bcomprehensive\b", re.IGNORECASE),
        re.compile(r"\bseamless\b", re.IGNORECASE),
        re.compile(r"\bdelve\b", re.IGNORECASE),
        re.compile(r"\bjourney\b", re.IGNORECASE),
        re.compile(r"\blandscape\b", re.IGNORECASE),
        re.compile(r"\badditionally\b", re.IGNORECASE),
        re.compile(r"\bcrucial\b", re.IGNORECASE),
        re.compile(r"\bfacilitate\b", re.IGNORECASE),
        re.compile(r"\bgarner\b", re.IGNORECASE),
        re.compile(r"\bintricate\b", re.IGNORECASE),
        re.compile(r"\binterplay\b", re.IGNORECASE),
        re.compile(r"\bpivotal\b", re.IGNORECASE),
        re.compile(r"\bshowcase\b", re.IGNORECASE),
        re.compile(r"\btapestry\b", re.IGNORECASE),
        re.compile(r"\btestament\b", re.IGNORECASE),
        re.compile(r"\butilize\b", re.IGNORECASE),
        re.compile(r"\bvibrant\b", re.IGNORECASE),
    ],
}

EMOJI_PATTERN = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000026FF"
    "\U00002700-\U000027BF"
    "\U0000FE0F"
    "]"
)

NARRATOR_COMMENT_PATTERN = re.compile(
    r"^#\s*(obviously|clearly|simply)\b",
    re.IGNORECASE,
)


def _has_clean_match(pat: re.Pattern[str], line: str) -> bool:
    """True when the pattern matches outside an identifier.

    Word boundaries already exclude most snake_case hits. This guard
    covers the rest: a match counts only when the chars on both sides
    are not `[A-Za-z0-9_]`, so names like `robust_center` never flag.
    """
    for m in pat.finditer(line):
        before = line[m.start() - 1] if m.start() > 0 else ""
        after = line[m.end()] if m.end() < len(line) else ""
        if before != "" and re.match(r"[A-Za-z0-9_]", before):
            continue
        if after != "" and re.match(r"[A-Za-z0-9_]", after):
            continue
        return True
    return False

def iter_doc_paths(root: Path) -> list[Path]:
    paths: set[Path] = set()

    for fixed in [
        root / "README.md",
        root / "AGENTS.md",
        root / "CLAUDE.md",
        root / "bench" / "README.md",
        root / "examples" / "README.md",
        root / "site" / "README.md",
    ]:
        if fixed.exists():
            paths.add(fixed)

    docs_dir = root / "docs"
    if docs_dir.exists():
        paths.update(docs_dir.glob("*.md"))

    design_docs = root / "docs" / "design"
    if design_docs.exists():
        paths.update(design_docs.glob("*.md"))

    site_top_docs = root / "site" / "docs"
    if site_top_docs.exists():
        paths.update(site_top_docs.glob("*.md"))

    public_docs = root / "site" / "public"
    if public_docs.exists():
        paths.update((public_docs / "docs").rglob("*.md"))
        paths.update(public_docs.glob("llms*.txt"))

    return sorted(paths)


def iter_python_paths(root: Path) -> list[Path]:
    paths: set[Path] = set()
    for rel in ("a7", "scripts"):
        base = root / rel
        if base.exists():
            paths.update(base.rglob("*.py"))
    return sorted(paths)


def check_python_comments(path: Path) -> list[Finding]:
    findings: list[Finding] = []
    with path.open("rb") as handle:
        for tok in tokenize.tokenize(handle.readline):
            if tok.type == tokenize.COMMENT and NARRATOR_COMMENT_PATTERN.match(tok.string):
                findings.append(Finding(path, tok.start[0], "narrator comment", tok.string.strip()))
    return findings


def check_file(path: Path) -> list[Finding]:
    findings: list[Finding] = []
    text = path.read_text(encoding="utf-8")

    in_code_fence = False
    in_frontmatter = False

    for idx, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.rstrip("\n")
        stripped = line.strip()

        if idx == 1 and stripped == "---":
            in_frontmatter = True
            continue
        if in_frontmatter:
            if stripped == "---":
                in_frontmatter = False
            continue

        if stripped.startswith("```"):
            in_code_fence = not in_code_fence
            continue
        if in_code_fence:
            continue

        if EMOJI_PATTERN.search(line):
            findings.append(Finding(path, idx, "emoji", line.strip()))

        for rule, patterns in BANNED_PHRASES.items():
            for pat in patterns:
                if rule == "agent-slop":
                    matched = _has_clean_match(pat, line)
                else:
                    matched = bool(pat.search(line))
                if matched:
                    findings.append(Finding(path, idx, rule, line.strip()))
                    break

    return findings


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    findings: list[Finding] = []

    for path in iter_doc_paths(root):
        findings.extend(check_file(path))
    for path in iter_python_paths(root):
        findings.extend(check_python_comments(path))

    if not findings:
        print("docs-style: ok")
        return 0

    print("docs-style: violations found")
    for f in findings:
        rel = f.path.relative_to(root)
        print(f"{rel}:{f.line_no}: {f.rule}: {f.snippet}")

    return 1


if __name__ == "__main__":
    sys.exit(main())
