# A7 release checklist

This file documents the release and debug build workflow for `a7-py`.

V1 `1.0.0` waits on all tracks in the [delivery roadmap](plan/delivery-roadmap.md):
core language, automatic memory, libraries and tools, concurrency, CPU AI,
actual GPU execution, and self-hosting parity (L73). Passing the commands below
alone does not qualify those tracks. The current package is a pre-1.0
development release.

## Release artifacts

A release includes:

- Python package built from `pyproject.toml`
- debug example binaries, when needed for diagnostics
- release example binaries, when needed for smoke testing
- static documentation site under `site/dist`
- changelog entry matching the release version

## Local prerequisites

- Python 3.13+
- `uv`
- Zig 0.17.1 on `PATH`
- Bun 1.3+ for the docs site

## Shared-machine limits

`A7_PYTEST_WORKERS` accepts integers `1` through `8` and defaults to `8`; the
compiler gate rejects other values upfront. Leave at least eight logical CPUs
free for other sessions. Because pytest worker counts do not bound Zig
subprocesses, restrict the gate's CPU affinity as well. On a 24-CPU Linux host
(CPUs 0–23), pin the gate to CPUs 0–15:

```bash
A7_PYTEST_WORKERS=8 taskset -c 0-15 ./run_release_checks.sh
```

Check the local CPU layout first and never pass `-n auto`. Qualify from an
isolated source snapshot and record its hashes; see the
[qualification record](audits/2026-10-07/qualification.md) for saved baseline
bounds. Historical checks do not verify the current checkout.

## Build profiles

Build and run all examples against golden output fixtures in any of the three
profiles:

```bash
uv run python scripts/build_examples.py --profile debug --backend zig --clean
uv run python scripts/build_examples.py --profile release --backend zig --clean
uv run python scripts/build_examples.py --profile fast --backend zig --clean
```

Outputs are written to `build/<profile>/zig/src/*.zig` and
`build/<profile>/zig/bin/*`. `debug` keeps Debug checks, `release` uses Zig
`ReleaseSafe`, and `fast` uses Zig `ReleaseFast`. All three profiles must match
the golden output fixtures.

## Full release gate

Run the same command that release CI uses:

```bash
./run_release_checks.sh
# Verify an intended tag before creating it:
./run_release_checks.sh --tag v0.3.0
```

The command verifies tag, `pyproject.toml`, and `docs/CHANGELOG.md` agreement
before building; an untagged run checks the package without claiming a tag.
It runs the compiler gate, installed wheel and source-distribution native checks,
docs checks, locked Python and Bun dependency audits, and Bandit, exiting
nonzero on any failure. It does not publish or create tags.

Python dependency auditing exports the locked requirements (including dev
dependencies) and checks them with pinned `pip-audit`.

After editing site content, run `(cd site && bun run sync:exports)` and review
the diff before running site checks. Ordinary builds do not update tracked
exports; the site check fails on stale exports, missing coverage, type errors,
failed publication tests, or broken internal links.

`run_all_tests.sh` runs:

- release version check (`verify_release_version.py`)
- mutation target validation (`mutation_harness.py --validate`)
- Zig-free source compile check (`verify_sources_check.py`)
- full pytest suite covering tokenizer, parser, semantic, safety, and Zig backend tests (pass `--no-zig` or `--fast` locally to skip Zig checks)
- Zig debug, release, and fast artifact builds (`build_examples.py --profile debug`, `release`, and `fast`)
- bench performance check (`bench_perf.py`)
- CLI error-stage matrix (`verify_error_stages.py`)
- docs style check (`check_docs_style.py`)
- committed secrets check
- package build (`uv build`)
- clean-venv wheel and source-distribution install smoke checks

The install verifier installs the built wheel and a source-rebuilt wheel into
clean virtual environments and runs the installed `a7` CLI through Zig codegen.

To generate and verify a local checksum manifest and check required site
archive members:

```bash
uv run python scripts/generate_release_manifest.py dist --output dist/SHA256SUMS
uv run python scripts/verify_release_manifest.py dist/SHA256SUMS
uv run python scripts/verify_archive_contents.py dist/a7-docs-site.tar.gz --require dist/llms.txt --require dist/llms-full.txt
```

The tag release workflow builds `dist/SHA256SUMS`, checks that the manifest
covers the package, docs, and native example archives, checks archive contents
against the example count from `scripts/project_status.py`, re-verifies hashes
and sizes, attaches GitHub artifact attestations, and uploads all files to a
draft GitHub release.

## Tagging

1. Move relevant `## Unreleased` notes under the target version heading in
   `docs/CHANGELOG.md`.
2. Verify the version in `pyproject.toml`.
3. Run `./run_release_checks.sh --tag v<version>`.
4. Commit the release preparation.
5. Tag and push:

```bash
git tag -a v0.3.0 -m "A7 v0.3.0"
git push origin master --tags
```

Pushing a `v*` tag triggers `.github/workflows/release.yml`, which re-runs the
release gate, builds the package, docs site, and release example artifacts, and
creates a draft GitHub release. Manual `workflow_dispatch` runs test the gate
and artifact builds without creating a release.

Before publishing the draft, download the assets and verify both checksums and
GitHub attestations:

```bash
uv run python scripts/verify_release_manifest.py SHA256SUMS
gh attestation verify a7_py-*.tar.gz --repo code5717/a7-py
gh attestation verify a7_py-*.whl --repo code5717/a7-py
gh attestation verify a7-docs-site.tar.gz --repo code5717/a7-py
gh attestation verify a7-example-artifacts-linux-x86_64-zig0.17.1-release.tar.gz --repo code5717/a7-py
```

Remove `dist/` before running `uv build` locally so stale wheels or source
distributions from older versions are not carried over.

The release workflow keeps permissions split: the gate/build job has read-only
repository contents access, and only the tag-only draft job holds
`contents: write`. The workflow does not publish to a package registry.

## Known release caveats

`a7-py` is not a sandbox. Compiled A7 binaries can do anything the generated Zig
and host runtime permit. Only compile and execute A7 source you trust. Open
language gaps remain tracked in `docs/STATUS.md`.
