# A7 Status

This document is the working status source for implemented behavior, open gaps,
and verification boundaries. Release-facing notes live in
[CHANGELOG.md](CHANGELOG.md).

## Current toolchain and verification

The toolchain pins Zig `0.17.1` (`a7/cli.py` `ZIG_VERSION`, CI/release
workflows, and `zig0.17.1` release archive names). Native builds require Zig
`0.17.1` on `PATH`.

Latest local non-native verification after the compiler remediation pass
(2026-12-01, commit `68b051a`):

- Non-zig pytest (`PYTHONPATH=. uv run pytest -n 4 -m "not zig and not slow"`):
  4831 passed, 0 failed (all 10 audited master non-zig failures resolved;
  native `zig` and `slow` tests remain unverified without Zig `0.17.1` on
  `PATH`).
- Recursion ratchet (`test/test_no_recursion.py`): 36 passed (empty allowlists).
- Error-stage matrix: 61/61 passed.
- Front-end `a7 check`: 69/69 passed (51 `examples/*.a7`, 17 `bench/*.a7`, and
  `a7 check --lib examples/modules/geometry.a7`).
- Docs style and site build checks passed.

The earlier [2026-11-12 Zig 0.17.1 upgrade audit](audits/2026-11-12-zig-0.17.1-upgrade.md)
(commit `e493e11`) verified 51/51 examples E2E, debug/release/fast artifacts,
docs style, secrets check, package build, and wheel/sdist native install
checks with Zig `0.17.1` on `PATH`, while recording the pre-remediation pytest
baseline (5223 passed, 11 failed, 1 xfailed).

The earlier [2026-11-12 push checkpoint](audits/2026-11-12-push-checks.md)
records the host Zig `0.17.0` vs. required `0.16.0` mismatch before the upgrade.

## V1 completion boundary

V1 (`1.0.0`) is incomplete. Decision L73 requires core language and automatic
memory, libraries and tools, structured concurrency, CPU AI, actual GPU
execution, and self-hosting parity before V1 publication.

- The [delivery roadmap](plan/delivery-roadmap.md) owns track ordering and
  evidence requirements.
- L69 authorizes separate per-file module scopes.
- L75 defers GPU execution while retaining V1's GPU publication requirement;
  see [Zig GPU research](research/2026-10-07-zig-gpu-support.md).
- L77 authorizes Goose-informed preparation (`GOOSE-1` through `GOOSE-6` in the
  roadmap) using [pinned research](plan/research/goose-2026-10-17.md). Zig
  remains the backend, C export stays deferred, and no new memory mechanism or
  syntax is approved.

## Current surface

### Compiler, CLI, and backend

- Zig is the only supported public backend. `a7` compiles to one combined Zig
  file and supports `check`, `check --lib`, `build`, `run`, `doctor`,
  `--timings`, and `--format json` (schema `3.0`).
- Entry files require `main :: fn()` (`main` cannot return an exit code;
  programs exit 0, or 134 on panic). Imported modules are exempt; `--lib` checks
  libraries without `main`.
- Output paths cannot overwrite input modules, diagnostics preserve imported
  source locations, and artifact reports exclude stale files.
- `a7 check FILE --layout` prints Zig field offsets, struct size, 64B line
  usage, and access counts matching `debug` and `release` builds (`fast` drops
  untagged union hidden tags).
- Integer `+`, `-`, `*`, and compound forms wrap by default; release builds
  lower proven-range results without wrapping unless `--no-nonwrap` is passed.
  Runtime shift counts are checked, and `MIN / -1`, `-MIN`, `MIN % -1`, and
  `math.abs(MIN)` wrap to defined values.
- Zig codegen emits native `switch` for constant scalar/enum matches, lowers
  `ref` parameters to `?*T` (L60), compares strings by content, elides unused
  loop labels (`ed0baff`), compiles capture-free nested functions, and exits 7
  on captured variables.
- Compiler internals in parser, type checker, AST comparison/display, Zig
  backend, and safety use explicit worklists and compact allocation graphs; both
  recursion scans in `test/test_no_recursion.py` report empty allowlists.

### Modules, generics, matching, and exact constants

- File-backed modules have separate scopes, underscore top-level privacy,
  distinct nominal identities, unified symlink/hardlink/realpath identity, and
  duplicate-import rejection (exit 6). Selected imports (`import "m" { A, B }`)
  bind public names; `using import` exits 6; L76 keeps import aliases local to
  their file (parsed forwarding exits 6; multi-dot type/literal syntax stays
  parse exit 5; [P-MOD-import-forwarding](plan/packets/P-MOD-import-forwarding.md));
  L28 rejects local bindings reusing the same file's aliases.
- Package-owned `Option(T)` and `Result(T, E)` are in scope everywhere
  (user redeclarations exit 6). Public stdlib remains `io` (`println_ok` and
  `read_line` return `Result(usize, io.IoErr)`) and `math`; registered `print`,
  `println`, and `eprintln` used as values exit 6; `std/ascii`, collections, and
  `std/string`/`std/mem` are unavailable.
- Exact-fit constant evaluation (`a7/exact_constants.py`, L61) computes exact
  results before destination fitting and enforces SPEC Appendix C growth, work,
  retention, binding-depth, and diagnostic limits (`C3`–`C10`). Constant float
  remainder follows truncation rules; bitwise `~` is not folded.
- Generics support inline generic functions, `@type_set` aliases, positional
  `union(tag)` specialization, `$N` value parameters (`usize`, `bool`, small
  ints, literals, unique call inference, matching forwarding), minimal `where`
  conjunctions, narrower-constraint forwarding, annotation/alias constraints,
  concrete pattern fitting, `[2]$T` element fitting, and analyzable immutable
  generic alias chains (`test/test_immutable_generic_aliases.py`). Duplicate
  function names exit 6 (`ALREADY_DEFINED`, L59).
- Tagged-union matching uses leading-dot arms (`case .none:`, `case .ok(v):`,
  `else:`, `_`), checks exhaustiveness (exit 6), rejects by-value binding of
  payloads holding `string`, rejects reversed constant ranges (exit 6), rejects
  bare undefined `case` identifiers (exit 6), and targets enclosing loops from
  unlabeled `break`/`continue` in match cases inside loops (L58).
- Source recursion is banned (including function-value cycles by type). Local
  function-pointer declarations without initializers exit 6 on proved
  uninitialized use ([P-FN-initialization](plan/packets/P-FN-initialization.md)).

### Cut language surface

- Multiple return values, destructuring, and user variadic parameters
  are cut from the runnable surface.
- Variadic parameters (`values: ..T`) parse then fail at semantic exit 6 with
  slice guidance.
- Multi-declaration/destructuring (`a, b := ...`) and multi-return spellings
  (`fn() (T, U)`, `ret a, b`) fail at parse exit 5. Return a named struct for
  multiple results.
- Collections, `std/string`, and `std/mem` stay deferred pending approval of
  [P-STD-collections-scope](plan/packets/P-STD-collections-scope.md).

### Safety pass and bounded repairs

- Safety tracks facts by declaration identity, joins across branches, loops,
  `defer` exits, and `fall` arms, clears file-scope facts across non-stdlib
  calls, and checks `defer` control-flow exits (exit 6).
- L74 repairs reject nil field access (`SAF-2`), double `del` (`SAF-8`), and
  direct alias use after `del`.
- Bounded repairs cover literal-index fixed-array slot aliases, dynamic-index
  slot invalidation, joined-allocation field-nil alias invalidation and
  selected-field `del` tracking, `implicit_ref_args` rejection for non-heap
  deletions, `ref` tagged-union `match` non-nil proofs, positive-constant
  modulo (`x % N`) bounds proofs, ordered-callee-effect replay (up to one
  conditional and source-sized budget), direct global reference stores, one-trip
  positive loop proofs, ref-to-fixed-array primitive indexing,
  single-Boolean-return and local-Boolean indexed guards, exact numeric
  reference writes, rejection-only readonly call/entry checks, literal-selector
  direct-call returns, and inferred concrete function and slice binding
  lowering.

### Benchmarks and examples

- Example E2E checks verify 51 programs against golden fixtures (`scripts/project_status.py`
  tracks exact counts). `scripts/verify_examples_e2e.py` passes (requires Zig
  `0.17.1` on `PATH`); `string.len` returns read-only `usize` byte length
  (L81), while scalar-filled fixed arrays remain rejected.
- `bench/` holds 17 ReleaseFast workloads (`scripts/bench_perf.py`). L53
  hardening defaults to 7 samples (minimum 5), rejects CV above 0.10, and
  enforces inherited CPU affinity. `--gate` requires a complete host pin and
  exits 1 above 1.15x pinned medians (`--pin --gate` exits 2).
- `bench/pins/cx89.json` covers 10 of 17 workloads (missing the 7 October `mem_*`
  workloads), so `--gate` rejects it before building. Host pins do not satisfy
  L38's C-relative runtime and live-memory limits.

## Active implementation priorities

1. Keep status and release facts script-derived, not hard-coded.
2. Qualify per-file module scopes and reporting in the combined release gate.
3. Resolve the numeric gates in [the v1 plan](plan/README.md) before changing
   arithmetic or casts (L3/L4 keep explicit widths and reject `int`, `uint`,
   `number`).
4. Split safety proofing into internal CFG, fact, obligation, proof-discharge,
   and backend-plan stages. `a7/proof_discharge.py` holds the thin boundary and
   milestones ([P-PROOF](plan/packets/P-PROOF-discharge-milestones.md), no
   CompCert claim); coordinate invasive CFG/fact splits with Track 1 safety
   work.
5. Finish generic specialization before broad cross-module generic workflows.
6. Maintain clean-venv wheel and source-distribution checks for `a7 check`,
   `a7 build`, `a7 run`, `a7 doctor`, and `a7 --version` on Linux x86_64.
7. Keep both recursion scans empty and extend deep pipeline tests for new
   compiler paths ([delivery roadmap](plan/delivery-roadmap.md)).
8. Keep compile-perf baselines documented via `--timings` and
   [bench/README.md](../bench/README.md); focus rewrite optimization
   on the Zig hop and safety-graph scaling rather than parallelizing the
   Python frontend.

## Known gaps and open defects

- **Safety alias and lifetime gaps**: Full `ref`/`del` alias and lifetime
  guarantees remain incomplete. Joined-allocation `b.ptr = nil` alias
  invalidation, joined-allocation `del b.ptr` on selected fields, and
  `implicit_ref_args` deletion of non-heap values are now rejected, while open
  items include stack-address escape
  ([P-REF-stack-expiration](plan/packets/P-REF-stack-expiration.md)), direct
  stack or inline `del`
  ([P-REF-deletion-origin](plan/packets/P-REF-deletion-origin.md)), broader
  slice/array/selected-field container identities
  ([P-REF-container-identities](plan/packets/P-REF-container-identities.md)),
  global nil-state summaries, parameter proof obligations, correlated
  branch/cleanup/loop-alias/callable-target holes exposed in isolated probes
  below, skipped-call policy ([P-REF-proven-skipped-call](plan/packets/P-REF-proven-skipped-call.md)),
  callable evaluation order ([P-CALL-evaluation-order](plan/packets/P-CALL-evaluation-order.md)),
  aggregate function-pointer initialization, and excluded trials `68f` and `f521`.
- **Generics and type checking**: Uncalled/global/imported generic escape
  rejections, generic `Option($T)` string-payload `match` enforcement, generic
  struct/union arity checks, `$T + $U` mismatch rejection, and unsigned
  generic negation checks are enforced. General runtime generic dispatch,
  generic propagation through mutable/captured/aggregate callback origins,
  forward global typing
  ([P-TYP-forward-globals](plan/packets/P-TYP-forward-globals.md)), and union
  discriminant proofs remain incomplete. Exact-evaluation `C11` emission
  qualification stays open.
- **Language and stdlib**: `new [N]T`, scalar-filled fixed-array
  initializers, collection modules (`P-STD-collections-scope`), concurrency
  (`P-CON-structured-tasks`), CPU AI, and GPU execution (L75) remain open or
  cut.
- **Diagnostics and site verification**: Remaining parse errors without source
  excerpts are tracked under `PAR-14`. Earlier site checks verified HTTP parity
  but did not qualify rendered browser interaction or accessibility without a
  browser connection.

## Planned work

Automatic memory is required for V1, with no production mechanism selected.
[P-MEM-mechanism-selection](plan/packets/P-MEM-mechanism-selection.md) compares
static reuse, reference counting with cycle policy, tracing, and hybrids under
L38 measurement rules and awaits ledger approval before runtime implementation.

The Python compiler remains the bootstrap; Zig handles codegen and native
integration. [P-BOOTSTRAP-parity](plan/packets/P-BOOTSTRAP-parity.md) outlines
self-hosting parity requirements (unapproved; CLI parity needs its own
disposition). A package registry is out of scope.

Standalone doc, test, and example sync work does not rewrite `a7/safety.py`
(historical path; now `a7/passes/safety.py`); the compiler remediation pass
landed targeted safety fixes in `a7/passes/safety.py`, while broader alias
and lifetime gaps stay open until their tracks land.

On the 2026-11-12 example corpus (measured via `--timings`; see
[bench/README.md](../bench/README.md) for current benchmark pins), Python
frontend time is ~3–43 ms (roughly 40% semantic, 27% codegen, 20% safety,
<10% lex/parse) while `zig build-exe` release/fast takes ~11–14 s per
program.

### Memory prototype baselines (W1–W5, unintegrated)

Bounded C and Zig Debug prototypes explored arena and RC contracts for the five
workload shapes. None qualify timing, full memory peaks, automatic A7 lowering,
or L38:

- **W1 / W4**: Alignment-fixed W1 passed 112 growth/corruption checks; W4
  returned-record fixtures passed 138 checks across 24 cases.
- **W2 (`memory-w2-verification.json`)**: Passed 75 Debug checks (48B C/arena,
  144B RC requested backing peaks).
- **W3 (`memory-w3-verification.json`)**: Passed 75 Debug cycle/cleanup checks
  (96B C/arena, 192B RC requested backing peaks).
- **W5 (`memory-w5-*.json`)**: Inline/pool C baselines passed 84 O0 checks and
  24 large traces (155 MiB stream); Zig `-fllvm` hit `SIGSEGV` in preflight
  while `-fno-llvm` passed 6 Debug smoke controls. Observer interception and
  optimized L38 checks remain open.

See `audits/2026-10-07/` for the JSON records.

## Unintegrated candidates and historical checkpoints

Substantial isolated safety, loop, callable, and readonly candidates were
evaluated under `tmp/v1-completion-2026-10-16/`,
`tmp/v1-completion-2026-10-17/`, and `tmp/v1-completion-2026-10-18/`, along with
earlier qualification checkpoints. None of the isolated `tmp/` candidates below
are integrated into the live compiler:

| Track / Snapshot | Observed outcome and open limits | Evidence |
| --- | --- | --- |
| Storage-identity / scalar-metadata / entry-owner / readonly-composition candidates | Improved bounded caller/readonly suites (up to 238/238 outcomes in composition), but `repeated_site_live`, nested distinct-owner, or `read(nil,false)` policy remain open | `tmp/v1-completion-2026-10-17/loop-provenance-composition/repeated-new-successor/readonly-composition/full238/PARENT-REVIEW.md` |
| Closed-root readonly adapter & summary admission | Passed 21 focused tests; failed broad readonly (166/193) and summary admission checks (9/9 calls) | `tmp/v1-completion-2026-10-18/readonly-revision11-review/performance-candidate/closed-root-adapter-successor2/PARENT-REVIEW.md` |
| Typed-reference `revision7`–`12` & `successor3`/`6`/`8`/`9`/`10` | Repaired bounded nullable/scalar/borrow cases (up to 92/93 focused, 11/13 callable), but mixed targets, captured targets, `set(nil)` write obligations, and callee rebinding remain incomplete | `tmp/v1-completion-2026-10-17/typed-reference-candidate/revision13/successor10/PARENT-EXECUTION-REVIEW.md` |
| Loop-composition / `ordered-stage4` / `revision13`–`17` / `composed2`–`5` / `lowering3` | Exposed and narrowed global/aggregate/loop/cleanup/deferred-write alias holes (up to 317/328 in `composed4`, 67/80 in `composed5`), leaving cleanup, zero-trip lowering, and nested-guard acceptances open | `tmp/v1-completion-2026-10-17/loop-composed5-controls/REPORT.md` |
| Primitive-place / location-handle / declaration / slice candidates (`9df00ac7`, `b37fc6f2`, `75ffeaec`, `f8485bac`, `e78ffbd7`, `3ba27b74`, `1ec7b7cf`, `04c5e959`) | Earlier isolated candidates up through `04c5e959`; `04c5e959` (`3982d76c`, `8bb066b3`, `9d2384c4`) landed scalar-store, field-prefix, numeric reference writes, inferred function/slice lowering, and L53 bench hardening | [Scalar-store audit](audits/2026-10-17-scalar-store.md), [Field-prefix audit](audits/2026-10-17-field-prefix.md) |
| Stack-escape & borrowed-deletion probes | Confirmed compiler acceptance of escaping stack refs and stack/inline `del` | `tmp/v1-completion-2026-10-18/stack-escape-reconciliation/REPORT.md` |
| Exact-budget reporting (`C3`–`C10`) | Integrated deduplicated per-initializer resource diagnostics; 209 focused nonnative tests passed | `tmp/v1-completion-2026-10-18/exact-budget-candidate/integration/REPORT.md` |
| External review provider runs (Oct 2026) | 19-scope Claude audit failed (`EAI_AGAIN`, zero tokens); V3 GLM OpenCode run failed on read-only log open | `tmp/v1-completion-2026-10-18/claude-arrays-retry/REPORT.md` |
| Earlier 2026-10-07 / 2026-10-08 checkpoints (`04330ece`, `1857e03`, `0d8b3938`, `e0c6235a`, `9164ac09`, `0d510421`, `27c4c26e`, `4e432638`, `158a8423`, `b26d502a`, `de578138`) | Qualified iterative traversal, stdio/stdlib loader, readonly entry, generics, L67 benchmarks, and stage13 modules before the Zig `0.17.1` upgrade | [Qualification history](audits/2026-10-07/qualification.md) |

## Audit evidence

The [audit index](audits/README.md) separates dated findings from current checks.
A passing example suite does not prove arbitrary programs safe or complete spec
coverage. The [execution plan](plan/execution.md) tracks correctness repairs and
approval packets.
