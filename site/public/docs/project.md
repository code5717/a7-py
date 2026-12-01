---
title: Project
nav: Project
group: Project
summary: Contribute to A7 and maintain the shared human and agent documentation.
order: 41
---

# Project

A7's compiler is written in Python. The documentation site uses Bun, Tailwind
CSS, and static HTML, served on GitHub Pages under `/a7-py/`.

## Contributing

Read the repository rules and source authorities before changing compiler code:

- [README](https://github.com/code5717/a7-py/blob/master/README.md) for CLI usage.
- [Specification](https://github.com/code5717/a7-py/blob/master/docs/SPEC.md) for language semantics.
- [Status](https://github.com/code5717/a7-py/blob/master/docs/STATUS.md) for current gaps.
- [Safety contract](https://github.com/code5717/a7-py/blob/master/docs/SAFETY_CONTRACT.md) for safety guarantees and limits.
- [Release checklist](https://github.com/code5717/a7-py/blob/master/docs/RELEASE.md) for required gates.

Changing existing syntax or compiler behavior requires showing current behavior,
proposed behavior, examples, and compatibility impact to the user and getting
explicit approval. Record each decision in `docs/plan/decisions.md`.
Documentation edits never authorize language changes.

## Website development

Website contributors need Bun 1.3 or newer (compiler users do not need Bun).
From the repository root:

```bash
cd site
bun install --frozen-lockfile
bun run build
bun run preview
```

Open the local URL printed by the preview server, keeping the `/a7-py/` base
path. Generated output goes to `site/dist`.

## Documentation maintenance

The shared Markdown corpus lives under `site/public/docs/`. A typed registry
connects pages, sections, examples, feature records, source links, and
navigation, and the build derives HTML, search entries, the sitemap, and agent
exports from that source. Keep nested reference topics aligned with their
Markdown twins, and preserve established routes and heading anchors when
moving content.

Synchronize tracked exports and verify the site after docs edits (see
[Release](/a7-py/docs/release.md#docs-gate) for details):

```bash
bun run sync:exports
bun run check
```

When language features, backends, or user-facing behavior change, update
`docs/CHANGELOG.md`, `README.md`, `docs/SPEC.md`, and `docs/STATUS.md`, and
keep `site/public/llms.txt`, `site/public/llms-full.txt`, and
`site/public/docs/` aligned. Current gaps belong in status; dated
investigations belong in `docs/audits/`. Every executable-support claim needs
evidence beyond parser acceptance.

## Verification

Write tests that check observable requirements or real failure modes. Passing
example fixtures do not prove full language, integration, or safety coverage.
For non-trivial compiler changes and before tagging, run `./run_release_checks.sh`
from the repository root. See [Release](/a7-py/docs/release.md) for included
checks and dependency audits.

## Deploy

The `Deploy Docs` GitHub Actions workflow publishes `site/dist` to GitHub Pages
under `/a7-py/`. Build and check locally before deploying, then verify HTML
routes, Markdown twins, `manifest.json`, and 404 responses on the live site.

## Security

`a7-py` is not a sandbox. The compiler emits Zig, and the host toolchain builds
native executables that run with the host account's permissions. Only compile
and execute source you trust. Follow the
[security policy](https://github.com/code5717/a7-py/blob/master/docs/SECURITY.md)
when reporting a vulnerability.
