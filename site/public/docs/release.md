---
title: Release
nav: Release
group: Project
summary: Repository-root release commands, native artifacts, dependency audits, and docs gates.
order: 42
---

# Release

The [repository release checklist](https://github.com/code5717/a7-py/blob/master/docs/RELEASE.md)
is authoritative. Run these commands from the `a7-py` repository root; wrap
site commands in subshells so your working directory stays at the root.

## Local gates

```bash
./run_release_checks.sh
# Before creating a tag, verify its version identity:
./run_release_checks.sh --tag v0.3.0
```

`./run_release_checks.sh` runs the exact gate used by release CI. It checks
tag, package, and changelog alignment before building, then runs the compiler
gate, installed wheel and source-distribution checks, docs checks, pinned
Python and Bun dependency audits, and Bandit. It never creates a tag or
publishes packages.

The compiler gate covers release version and mutation target checks; Zig-free
source compile checks (`verify_sources_check.py`); tokenizer, parser, semantic,
and codegen tests; debug, release, and fast native example builds and golden
E2E checks (`build_examples.py`); the bench performance check (`bench_perf.py`);
the CLI error-stage matrix; docs style; secrets scanning; packaging; and
clean-venv wheel and sdist installs (pass `--no-zig` or `--fast` to
`./run_all_tests.sh` locally when Zig is absent). Installed binaries must build
and run under Zig Debug and ReleaseSafe. On shared machines, bound workers and
CPU affinity with `A7_PYTEST_WORKERS` (1..8) and `taskset` as shown in
`docs/RELEASE.md`.

A passing site build or dependency audit alone does not qualify the compiler
or V1 tracks.

## Debug and release artifacts

```bash
uv run python scripts/build_examples.py --profile debug --backend zig --clean
uv run python scripts/build_examples.py --profile release --backend zig --clean
uv run python scripts/build_examples.py --profile fast --backend zig --clean
```

Each builder runs the compiled binaries and compares stdout against
`test/fixtures/golden_outputs/*.out`.

| Profile | Generated source | Native binaries |
| --- | --- | --- |
| Debug (`debug`) | `build/debug/zig/src/` | `build/debug/zig/bin/` |
| Release (`release`) | `build/release/zig/src/` | `build/release/zig/bin/` |
| Fast (`fast`) | `build/fast/zig/src/` | `build/fast/zig/bin/` |

## Docs gate

After intentional Markdown edits, synchronize tracked exports explicitly:

```bash
(cd site && bun run sync:exports)
```

Then validate docs style, types, coverage, tests, build, exports, and links:

```bash
uv run python scripts/check_docs_style.py
(cd site && bun install --frozen-lockfile && bun run check)
```

`bun run build` never rewrites tracked exports; `bun run check:exports` fails
when exports are stale. The Pages workflow deploys `site/dist` under `/a7-py/`.

## Required archive files

The docs archive must include:

- `dist/llms.txt` and `dist/llms-full.txt`
- `dist/docs/index.md` and every public Markdown page
- `dist/docs/agent-usage.md`, `dist/docs/release.md`, and `dist/docs/status.md`
- Nested `dist/docs/language/*.md` files and `dist/docs/manifest.json`

The manifest, search index, sitemap, HTML routes, and Markdown twins must match
before release. Live Markdown endpoints must serve without JavaScript.

## Native artifacts

Native artifact archives carry platform and toolchain tags, such as
`a7-example-artifacts-linux-x86_64-zig0.17.1-release.tar.gz`. The release
workflow reads the expected example count from `scripts/project_status.py` and
verifies archive contents.

Build and check a local checksum manifest after creating release archives:

```bash
uv run python scripts/generate_release_manifest.py dist --output dist/SHA256SUMS
uv run python scripts/verify_release_manifest.py dist/SHA256SUMS
uv run python scripts/verify_archive_contents.py dist/a7-docs-site.tar.gz --require dist/llms.txt --require dist/llms-full.txt
```

## Publishing requirements

Before tagging, move `Unreleased` notes into the target version in
`docs/CHANGELOG.md`, verify `pyproject.toml`, remove stale `dist/` artifacts,
and pass `./run_release_checks.sh`. Pushing a `v*` tag triggers the release
workflow to create a draft GitHub release with attached artifacts. Verify
downloaded checksums and GitHub artifact attestations before publishing the
draft. The workflow does not publish to a package registry.

Building the site locally does not deploy it or publish a compiler release. See
[Project](/a7-py/docs/project.md) for contributor workflow.
