# Repository documentation

The [project README](../README.md) covers installation and CLI usage. The
[release checklist](RELEASE.md) covers build and release commands.

## Use the language

| Need | Document |
| --- | --- |
| Look up syntax and semantics | [Language specification](SPEC.md) |
| Check what the compiler implements | [Status](STATUS.md) |
| Browse runnable programs | [Examples](../examples/README.md) |
| Understand an error | [Diagnostic catalog](ERROR_CATALOG.md) |
| Check safety guarantees and gaps | [Safety contract](SAFETY_CONTRACT.md) |
| Read release changes | [Changelog](CHANGELOG.md) |

The specification includes planned features. Status records which features
the compiler implements and what the checks cover.

<a id="use-and-change-the-compiler"></a>

## Change the compiler or docs

| Need | Document |
| --- | --- |
| Find compiler stages and modules | [Architecture](ARCHITECTURE.md) |
| Follow repository working rules | [Agent/contributor instructions](../AGENTS.md) |
| Run verification and package checks | [Release checklist](RELEASE.md) |
| Understand the trust boundary | [Security policy](SECURITY.md) |
| Maintain the public docs and exports | [Documentation maintenance](../site/public/docs/project.md#documentation-maintenance) |
| Build or style the site | [Site README](../site/README.md), [design decisions](../site/docs/research-decisions.md) |

The compiler lives in [`a7/`](../a7/), tests in [`test/`](../test/), and release
and verification commands in [`scripts/`](../scripts/). See the
[benchmark guide](../bench/README.md) for timing and host-specific pins.

## Read the public docs

The [public docs index](../site/public/docs/index.md) lists the guides in
`site/public/docs/`. Those pages feed the [compact agent index](../site/public/llms.txt)
and the [full public corpus](../site/public/llms-full.txt).
[Agent usage](../site/public/docs/agent-usage.md) lists fetch commands and paths.
The tables below index repository research and historical records.

<a id="continue-safety-design-work"></a>

<a id="plan-v1"></a>

## Follow decisions and design work

The [plan index](plan/README.md) maps work, approvals, and dated handoffs.
[Status](STATUS.md) and the [delivery roadmap](plan/delivery-roadmap.md) track
current todos. The [decision ledger](plan/decisions.md) records user approvals.

| Research or proposal | Scope |
| --- | --- |
| [Safety research](lang-safety/README.md) | Rationale, edge cases, and comparisons, with a historical [handoff](lang-safety/HANDOFF.md) and [decision record](lang-safety/08-decisions.md) |
| [Memory plan](plan/memory.md) | Proposed automatic-memory design |
| [Plan research](plan/research/README.md) | Advisory studies and reviews |
| [Research index](research/README.md) | Advisory compiler, IR, GPU, and language-needs studies |
| [Language inspirations](inspirations.md) | Ideas from other languages and their A7 dispositions |
| [Array programming proposal](design/array-programming.md) | Proposed tensor and accelerator syntax |
| [Learned compiler IR optimization](research/dl-ir-optimization-2026-10-04.md) | Research survey, with a [technical companion](research/dl-ir-methods-and-encodings-2026-10-04.md) on input encodings, rewrite search, and validation |
| [Language needs survey](research/language-needs/00-read-over.md) | Cross-language needs matrix covering correctness, stdlib, generics, numerics, memory, concurrency, and GPU tracks |
| [Zig GPU research](research/2026-10-07-zig-gpu-support.md) | Toolchain evidence and [compile-only probe records](research/evidence/2026-10-07-zig-gpu/README.md) |

<a id="historical-reports-and-artifacts"></a>

## Find historical evidence

The [audit index](audits/README.md), [archived V1 plan](plan/archive/v1-plan-before-2026-10-16.md),
and [archive notes](archive/README.md) preserve dated work and verification
limits. [Error analysis](archive/ERROR_ANALYSIS.md) describes the earlier 36-example
compiler state. See [Status](STATUS.md) for current evidence.
The [October site design record](archive/design-system.md) preserves the earlier site's
layout and typography.

The [pointer syntax analysis](archive/POINTER_SYNTAX_ANALYSIS.md) transcribes the
historical pointer-syntax design PDF as Markdown. The
[specification](SPEC.md#35-reference-semantics) and
[safety contract](SAFETY_CONTRACT.md#reference-surface) describe the current
reference syntax. Seven original PDF renderings (including six alternate layouts
removed on 2026-09-19) remain in Git history.

To trace documentation changes in Git, run:

```bash
git log -- README.md docs site/public/docs site/public/llms.txt site/public/llms-full.txt
```

Preserve original dates, qualifications, and sources when citing historical records.
