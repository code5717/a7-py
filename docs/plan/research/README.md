# Plan research

Status: advisory evidence behind the [v1 plan](../README.md) and the
[memory plan](../memory.md). No report approves a language change, verifies an
implementation or qualifies a release. User decisions are in the
[ledger](../decisions.md). The v1 plan turns the recommendations into approval
gates.

Current reconciliation: [Research status, 2026-09-20](research-status-2026-09-20.md).

[Language inspirations](../../inspirations.md) indexes the language comparisons
and distinguishes research inputs from A7 decisions.

[Lobster lessons for A7, 2026-10-17](lobster-2026-10-17.md) reviews official
documentation on inferred borrowing, runtime RC, specialization and isolated
workers. It records proposed experiments and compatibility limits; no Lobster
compiler or benchmark was run.

[Lisp families for A7, 2026-10-17](lisp-family-2026-10-17.md) compares macros,
compilation phases, recovery, live development and runtime dependencies using
primary sources. Its experiments remain proposals; no Lisp runtime or syntax
is adopted.

[Goose research for A7, 2026-10-17](goose-2026-10-17.md) examines pinned compiler,
runtime, tests and benchmark sources. It prepares data-stack, compact-layout,
construction and isolation proposals through Zig. C export is deferred; no
memory mechanism or new language behavior is selected.

[Scalar-reference reads, 2026-10-16](scalar-reference-reads-2026-10-16.md)
compares implicit scalar loads with preserved reference identity, records current
compiler probes and revises P-REF. The behavior remains proposed.

[Global constants and declaration order](global-constants-2026-09-20.md)
compares A7, Odin, Zig, Go and Rust (`global-constants-evidence.json` pruned to
Git history). L47 selects development of exact-fit untyped constants. The
[revised packet](../packets/P-TYP-forward-globals.md) contains the proposed
details. The [nonfinite baseline](untyped-nonfinite-baseline-2026-09-20.md)
verifies existing typed routes to infinity and NaN (raw JSON baselines
`untyped-constants-baseline-2026-09-20.json`,
`untyped-constants-native-2026-09-20.json`,
`untyped-exponent-baseline-2026-09-20.json`,
`untyped-formatting-baseline-2026-09-20.json`,
`untyped-intermediate-baseline-2026-09-20.json`,
`untyped-rounding-baseline-2026-09-20.json`,
`untyped-contexts-baseline-2026-09-20.json`,
`untyped-corpus-baseline-2026-09-20.json`, and
`untyped-nonfinite-baseline-2026-09-20.json` were pruned from the working tree
and remain recoverable in Git history).
L47 now authorizes production implementation; verification remains open. The
[GLM proposal review](untyped-constants-glm-review-2026-09-20.md),
[first candidate review](untyped-candidate-2026-09-20/controller-review.md),
[numeric follow-up](untyped-candidate-followup-2026-09-20/controller-review.md),
[independent IEEE cases](untyped-ieee-acceptance-2026-09-20.md),
[stored-bit verification](untyped-ieee-verification-2026-09-20/README.md),
[final GLM code review](untyped-candidate-glm-2026-09-20/README.md),
[production acceptance review](untyped-production-2026-09-20/acceptance-review.md),
[GLM resource proposal](untyped-constant-resource-policy-2026-09-20.md), and
[resource-policy review evidence](untyped-resource-review-evidence-2026-09-20/README.md)
record the candidate implementation, verification, and resource reviews.

The [GLM memory and security reconciliation](memory/research-status-2026-09-20-glm.md)
separates recorded safety evidence from current decisions. The
[recovered inputs](recovered-inputs/README.md) preserve additional briefs and
research notes, with provenance, hashes, and explicit exclusions.

## 2026-09-18 and later: the concept programmes

Seven research programmes are listed below, starting from material the user supplied on 2026-09-18. They are
organized by concept, not by any product's feature list: the concepts are named
in [CONCEPTS.md](CONCEPTS.md), every supplied idea is deduplicated and ruled in
[CLAIMS.md](CLAIMS.md), and [EVALUATION.md](EVALUATION.md) sets how deeply each
is researched — a report, a section, or a one-paragraph ruling, judging agent
value above human value.

| Programme | What it covers | State |
| --- | --- | --- |
| [tooling](tooling/README.md) | Debug information, testing compilers, static and dynamic analysis, developer tooling, verified compilation, prevention by design, agentic debugging, visualization, proofs | 3 of 10 written |
| [runtime-model](runtime-model/README.md) | Determinism, heterogeneous pipelines, snapshots and arenas, live reload, multi-target IR, loop editing | claims audit written |
| [live-environment](live-environment/README.md) | Continuous evaluation, direct manipulation, bidirectional mapping, value visualization, structural editing | claims audit written |
| [language-facilities](language-facilities/README.md) | Condition systems, compile-time execution, layout control, structural programs, moldable inspection, live targets | not started |
| [optimization](optimization/README.md) | Profile-guided and learned optimization, context profiles, AI in the compiler behind a verifier | 1 of 3 written |
| [hardware-export](hardware-export/README.md) | Compiling software into hardware: HLS, hardware construction languages, the hardware/software split | written |
| [ir](ir/README.md) | An intermediate representation for A7: the design space, and a concrete proposal | not started |

Standalone reports outside the programmes:

- [bend-for-a7.md](bend-for-a7.md): what A7 might take from Bend 2 (paired with [comparative/bend.md](../../lang-safety/comparative/bend.md))
- [modules-odin-zig-go.md](modules-odin-zig-go.md): module systems comparison
- [cpu-memory-dop.md](cpu-memory-dop.md): CPU memory path, mmap weight loading, and data-oriented programming for model inference
- [cpu-ai-contract-boundaries.md](cpu-ai-contract-boundaries.md): CPU AI contract boundaries
- [autodiff-transitions.md](autodiff-transitions.md): autodiff tape and gradient transitions
- [concurrency-transitions.md](concurrency-transitions.md): concurrency transition contract draft
- [consuming-results.md](consuming-results.md): consuming result payloads
- [zig-free-features.md](zig-free-features.md): features inherited from Zig and what a future x86 backend must reproduce

## 2026-09-14 research reports

Codex CLI and OpenCode GLM sessions wrote these reports for the v1 plan on
2026-09-14. Plan Mode blocked the controlling session from writing them into the
repository, so they were recovered from temporary output on 2026-09-15.

| Report | Reviewer | Source session | Scope | Limits |
| --- | --- | --- | --- | --- |
| [AI frameworks](ai-frameworks-codex.md) | Codex CLI | `2026-09-14T23-06-34`, `01a0a187-4fde` | JAX, PyTorch, TensorFlow, numerical libraries, float contract, mixed precision, autodiff, acceptance scenarios | No library built, benchmarked or runtime-qualified |
| [Hardware and providers](hardware-providers-codex.md) | Codex CLI | `2026-09-14T23-10-35`, `01a0a18a-fd95` | CPU, GPU, NPU, TPU, FPGA and custom accelerators; providers; backend roadmap | Vendor pages change; no hardware qualified |
| [Language features](language-features-codex.md) | Codex CLI | `2026-09-14T23-12-26`, `01a0a18c-ae30` | Whole-language inventory, packages A–G, dependencies, milestones | Selective source inspection and in-memory probes only |
| [Memory design](memory-design-codex.md) | Codex CLI | `2026-09-14T23-11-54`, `01a0a18c-3179` | Ownership, allocation, regions, tensor storage lifetime | Existing GLM findings attributed, not revalidated |
| [Memory and security](memory-security-glm.md) | OpenCode `zai-coding-plan/glm-5.3` | `ses_f5e72fdbdffe69uM5qrarD64we` | Whole-language memory safety, security boundaries, approval questions | Compile-only memory evidence; no payload executed |
| [Numerical policy](numerical-policy-glm.md) | OpenCode `zai-coding-plan/glm-5.3` | `ses_f5e785e0affeur2XQ9Cxc2wgdE` | Float semantics, mixed precision, allocation arithmetic, native buffers, checkpoint security | No tests executed; A7 facts from the audited revision |
| [Ownership versus Zig and Odin](ownership-zig-odin-glm.md) | OpenCode `zai-coding-plan/glm-5.3` | `ses_f5e8d4575ffeZ28gnTCHhUeUuP` | Immutable arguments, parameter modes, Zig, Odin and Jai comparison | The second section corrects and withdraws parts of the first. The correction is authoritative |

Codex session identifiers refer to rollout files under `~/.codex/sessions` on the
author's machine. They are provenance records, not repository links.

## Memory design inputs, 2026-09-15 and 2026-09-16

The [memory directory](memory/) supports the
[memory brainstorm record](../memory-brainstorm.md) and the
[memory plan](../memory.md). The brainstorm record explains the order in which
these inputs were produced.

### Summaries by the controlling session

| File | Content |
| --- | --- |
| [Synthesis](memory/synthesis.md) | Agreement, disagreement, decisions and falsifying programs across the advisors; where the plan departed |
| [Edge-case audit](memory/edge-case-audit.md) | Summary, blockers, current-compiler defects and gate crosswalk for the five audits of memory plan revision 1 |
| [Reviews](memory/review/README.md) | State and findings of the Kimi, Qwen and GLM reviews of memory plan revision 2 |
| [Storage reuse study](memory/reuse-languages.md) | Carp, Koka, Lean 4 and Roc: what is static, what the count buys, FP²'s limits, corrections to earlier documents |
| [Functional memory fact check](memory/functional-memory-fact-check.md) | Two user-supplied texts on Perceus, region inference, substructural types and escape analysis; corrections and A7 relevance; six items checked against sources |
| [Gemini comparison](memory/gemini-comparison.md) | Gemini table of Koka, Lean 4, Roc, MLKit and Carp, supplied by the user; annotations checked except MLKit |
| [Advisor prompt](memory/advice-prompt.md) | Prompt sent to GLM, Fable and Grok |
| [Review prompt](memory/review-prompt.md) | Prompt sent to Kimi, Qwen and GLM |

### Evidence, preserved verbatim

| File | Author | Content |
| --- | --- | --- |
| [Notes A](memory/notes-a-lang-safety-01-04.md) | Reading subagent | `lang-safety` 01–04 |
| [Notes B](memory/notes-b-lang-safety-05-07.md) | Reading subagent | `lang-safety` 05–07, Codex review, compile-time knowledge |
| [Notes C](memory/notes-c-decisions-handoff-modes.md) | Reading subagent | Decision register, HANDOFF, parameter modes |
| [Notes D](memory/notes-d-conversions-narrowing-edge-cases.md) | Reading subagent | Conversions, narrowing, 12 edge cases |
| [Notes E](memory/notes-e-comparative-languages.md) | Reading subagent | All 13 comparative language studies |
| [Notes F](memory/notes-f-plan-memory-research.md) | Reading subagent | Plan memory, security, ownership and numerical research |
| [Notes G](memory/notes-g-language-ai-hardware.md) | Reading subagent | Plan language, AI and hardware research |
| [Notes H](memory/notes-h-audits-pdfs-current-memory.md) | Reading subagent | Audits, pointer-syntax PDFs, current memory surface, fixtures |
| [GLM advice](memory/advice-glm.md) | OpenCode `zai-coding-plan/glm-5.3` | Architecture, concepts, hard cases, prior art, plan critique |
| [Fable advice](memory/advice-fable.md) | Claude Fable subagent | Verified codegen facts, analyses, stores and handles, hard cases, prior art, plan critique |
| [Grok advice](memory/advice-grok.md) | Grok CLI | Architecture, concepts, hard cases, prior art, plan critique; contains two successive drafts |
| [Audits 1–5](memory/audit/) | Five audit subagents | Edge cases in memory plan revision 1 |
| [Qwen review](memory/review/qwen.md) | Qwen Code CLI | Review of memory plan revision 2 |
| [Kimi review](memory/review/kimi.md) | Kimi CLI | Review of memory plan revision 2 |
| [Language reports](memory/languages/) | Claude research subagents | Carp (with a re-check of two findings), Koka, Lean 4 and Roc memory management |

## Reading the evidence

- Each evidence file starts with a provenance header: source, session where one
  exists, date and status. The body below it is unchanged, except that nine lines
  of progress narration before the GLM memory-and-security report heading were
  removed.
- Reading notes paraphrase their sources, cite line numbers and mark their
  inferences. They may contain small citation errors; check the cited line before
  relying on it.
- Advisors and audits use their own names for concepts. The
  [synthesis](memory/synthesis.md) maps them to the plan's terms.
- Reports cite absolute paths such as `/home/cx89/Projects/pl-dev/a7-py/...` from
  the author's checkout. Those links do not resolve on other machines. They are
  kept as historical citations, like the broken citations recorded in the
  [2026-09-14 docs cleanup report](../../audits/2026-09-14/docs-cleanup-report.md).
- Code blocks labeled `a7` in these reports include proposed syntax, pseudocode
  and `#` comments. They are not runnable A7 examples.
- Reviewers accessed external sources on 2026-09-14. Their claims were not
  rechecked for the plan.
- The language reports accessed sources on 2026-09-16. Each labels claims that
  come from DeepWiki, search snippets or its own inference.
- All Markdown research reports and summaries remain in place. Raw probe
  archives (`.tar.gz`), JSONL inventories/transcripts (`.jsonl`), and raw
  non-Markdown baseline/probe dumps in `untyped-*-2026-09-20` (and the JSON
  baselines listed above) were pruned from the working tree to keep docs clean
  and remain recoverable from Git history before this cleanup.
