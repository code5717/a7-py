# AGENTS.md

A7 compiler repository (`a7/`, `test/`, `scripts/`, `site/`).

- CLI discovery: `uv run a7 --help` and `uv run a7 doctor --format json`
- Local verification (no Zig): `A7_PYTEST_WORKERS=4 ./run_all_tests.sh --fast`
- Static & docs checks: `PYTHONPATH=. uv run pytest test/test_no_recursion.py`, `uv run python scripts/check_docs_style.py`, `uv run python scripts/verify_error_stages.py --mode-set all --format both`
- Site verification: `(cd site && bun run check)`
