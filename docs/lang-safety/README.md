# Memory-safety reference for A7

This directory holds memory-safety research, proposals, decision records, and
reviews written before 2026-09-14. The [v1 decision ledger](../plan/decisions.md)
holds current user decisions and supersedes parts of these notes.

## Reading status

An accepted design decision in this directory does not mean the compiler
implements it. Code pointers and implementation assessments describe the tree
their authors examined at the time.

| Need | Read |
| --- | --- |
| Usage and release guidance | [repository README](../../README.md), [release checklist](../RELEASE.md) |
| What the compiler enforces today | [compiler safety contract](../SAFETY_CONTRACT.md) |
| Current gaps | [STATUS.md](../STATUS.md) |
| User decisions (ledger L1–L22) | [docs/plan/decisions.md](../plan/decisions.md) |
| V1 plan and approval gates | [docs/plan/README.md](../plan/README.md), [memory plan](../plan/memory.md) |
| Other repository docs | [documentation index](../README.md) |

### Superseded directions (2026-09-16)

The ledger replaces these parts of the earlier research while keeping the
original files intact:

| Research direction | Replaced by |
| --- | --- |
| `int`, `uint`, `number` as primary types; width types FFI-only (D.001, D.002) | Explicit widths only; `number` removed (L3, L4) |
| Non-overflowing arithmetic through bignum promotion (D.003); range proofs for `+ - *` | `+`, `-`, `*` wrap (L5). Division, shifts, narrowing casts, and size arithmetic stay under gate G3 |
| Finite-only floats (`Fin<F>`, "no NaN, no inf") | IEEE 754 floats as in Zig and C (L16; gate G1) |
| Parameter-mode keywords, inferred modes, no storable references (proposed D.040, D.041, D.049) | Rejected. Immutable argument bindings with no mode syntax (L6); ownership becomes internal ([memory plan](../plan/memory.md)) |
| Explicit ownership with `new`/`del` (current syntax) | Direction: automatic compile-time memory invisible to users (L15, L17–L22; [memory plan](../plan/memory.md)). Removing `del` still needs approval |
| `cast(T, x)` kept (D.024) or removed (D.038) | Neither; open under gate G3 |

## Research contract and reading map

Target design contract:

> The A7 compiler statically rejects any program that can violate memory safety.
> Emitted Zig is memory-safe on its own and remains memory-safe under
> `zig build -O ReleaseFast` (with Zig runtime safety checks disabled). Memory
> safety is a property of the emitted source rather than backend flags, and the
> language provides no `unsafe` escape hatch.

> Status note (2026-09-16): this is a design goal, not the enforced state.
> [SAFETY_CONTRACT.md](../SAFETY_CONTRACT.md) lists what the compiler enforces.
> The [memory plan](../plan/memory.md) section 1 proposes amending this contract
> (gate M16). Plan gate G9 leaves open whether releases use `ReleaseFast` or
> `ReleaseSafe`.

| # | File | Contents | Purpose |
| --- | --- | --- | --- |
| 01 | [`01-invisicaps.md`](./01-invisicaps.md) | Fil-C InvisiCaps, FUGC garbage collector, FilPizlonator LLVM pass, disassembly walkthrough | Contrast runtime capability enforcement on legacy C with A7's static model |
| 02 | [`02-sanitizers.md`](./02-sanitizers.md) | ASan, MSan, LSan, TSan, HWASAN, UBSan, CFI, `-fbounds-safety`, SafeStack, ShadowCallStack, PAC | Dynamic baseline A7 aims to clear statically |
| 03 | [`03-hardware.md`](./03-hardware.md) | CHERI / Morello, ARM MTE, SPARC ADI, Intel LAM / CET, ARM PAC | Hardware-hardening options for linked C and OS code |
| 04 | [`04-comparison.md`](./04-comparison.md) | Coverage matrix, cost matrix, decision tree, four ideas worth taking | Mechanism selection per safety property |
| 05 | [`05-for-a7.md`](./05-for-a7.md) | Zero-runtime-error contract, phased plan, codegen discipline, no-trap test | Implementation guide for safe emitted Zig |
| 06 | [`06-compile-time-safety.md`](./06-compile-time-safety.md) | Definite assignment, non-null types, sum types, affine types, borrow checking, regions, generational refs, MVS, capabilities, refinements, dependent types, effects, comptime | Reference catalog for static-analysis passes |
| 07 | [`07-language-review.md`](./07-language-review.md) | Pre-`a7/safety.py` codebase audit with `file:line` citations, severity ranking, and minimal fixes | Historical gap list; verify current gaps against SAFETY_CONTRACT and STATUS |
| 08 | [`08-decisions.md`](./08-decisions.md) | Phase C decisions: Cluster CA (23 decisions) accepted, Clusters CB–CG pending | Superseded on D.001–D.005 and numeric rules by the ledger; [HANDOFF.md](./HANDOFF.md) section 2 records CB accepted (2026-05-11) and CC proposed |
| - | [`narrowing.md`](./narrowing.md) | Flow-sensitive narrowing for Cluster CD, patterns, invalidation rules, precision trade-offs | Design notes for value-narrowing proofs |
| - | [`conversions.md`](./conversions.md) | Method, constructor, and operator conversions across 9 languages and narrowing-driven check elision | Design notes for Cluster CB conversions |
| - | [`compile-time-knowledge.md`](./compile-time-knowledge.md) | Knowledge-accumulation model, three knowledge tiers, abstract interpretation, refinement, epistemic logic | Epistemic model behind safety proof rules |
| - | [`parameter-modes.md`](./parameter-modes.md) | `borrow`/`inout`/`consume` research comparing Hylo, Swift, Mojo, and Odin | Cluster CC notes, superseded by L6 and the memory plan |
| - | [`HANDOFF.md`](./HANDOFF.md) | State as of 2026-05-11, Codex findings, 9-pass design, `cast()` table, delivery phases, 2026-09-16 status notes | Entry point for the history of this design work |
| - | [`codex-review.md`](./codex-review.md) | Codex review of soundness, ergonomics, performance, and inconsistencies, with findings-status table | Design review cited by HANDOFF.md |

## Phase A: edge-case enumerations (`edge-cases/`)

Subcases, cross-gap interactions, failure modes, and Phase C open questions for
the 12 gaps in `07-language-review.md`:

| File | Gap |
| --- | --- |
| [`edge-cases/01-cast.md`](./edge-cases/01-cast.md) | Cast classification (lossless / truncating / bit-cast / forbidden) |
| [`edge-cases/02-nullable-pointers.md`](./edge-cases/02-nullable-pointers.md) | Splitting `ref T` (non-null) from `?ref T` |
| [`edge-cases/03-definite-assignment.md`](./edge-cases/03-definite-assignment.md) | Flow-sensitive must-be-assigned analysis |
| [`edge-cases/04-nonzero-division.md`](./edge-cases/04-nonzero-division.md) | `NonZero<T>` and division/modulo discipline |
| [`edge-cases/05-stack-budget.md`](./edge-cases/05-stack-budget.md) | Compile-time max-stack-depth proof |
| [`edge-cases/06-typed-arithmetic.md`](./edge-cases/06-typed-arithmetic.md) | Range tracking and typed overflow operators |
| [`edge-cases/07-bounded-indexing.md`](./edge-cases/07-bounded-indexing.md) | Four-pattern bound proof and `try_get` |
| [`edge-cases/08-option-result.md`](./edge-cases/08-option-result.md) | `Option<T>` / `Result<T, E>` stdlib shapes |
| [`edge-cases/09-refinement-lite.md`](./edge-cases/09-refinement-lite.md) | Refinement-lite type kit (`Bounded`, `Index`, `NonZero`, `Fin`) |
| [`edge-cases/10-affine-ownership.md`](./edge-cases/10-affine-ownership.md) | Affine ownership and `inout`/`borrow` parameter modes |
| [`edge-cases/11-finite-floats.md`](./edge-cases/11-finite-floats.md) | `Fin<F>` and NaN/inf discipline |
| [`edge-cases/12-ffi-boundary.md`](./edge-cases/12-ffi-boundary.md) | FFI: boundary where language enforcement stops |

> Status note (2026-09-16): L5 changes gap 06 (wrapping `+ - *`), L6 and the
> memory plan supersede gap 10, L16 withdraws finite-only floats in gap 11, and
> gate G5 leaves gap 08 open.

## Phase B: comparative studies (`comparative/`)

How reference languages handle the 12 gaps. [`comparative/README.md`](./comparative/README.md)
indexes the directory and cross-cutting observations.

| File | Language | Focus |
| --- | --- | --- |
| [`comparative/ada.md`](./comparative/ada.md) | Ada / SPARK | Static safety checks and SPARK ownership model |
| [`comparative/ada-deep-dive.md`](./comparative/ada-deep-dive.md) | Ada (whole language) | Distinct types, packages, generics, tasking, and aspect specs |
| [`comparative/rust.md`](./comparative/rust.md) | Rust | Expressiveness bar for lifetimes and borrowing |
| [`comparative/hylo.md`](./comparative/hylo.md) | Hylo | Compile-time memory safety without lifetime annotations |
| [`comparative/zig.md`](./comparative/zig.md) | Zig | A7's backend and checks removed under `-O ReleaseFast` |
| [`comparative/cyclone.md`](./comparative/cyclone.md) | Cyclone | Safe-C dialect, region inference, and migration cost |
| [`comparative/pony.md`](./comparative/pony.md) | Pony | Six reference capabilities for race-free concurrency |
| [`comparative/austral.md`](./comparative/austral.md) | Austral | Pure linear types and a small borrow checker |
| [`comparative/swift.md`](./comparative/swift.md) | Swift | Production `borrowing`, `consuming`, and `inout` deployment |
| [`comparative/mojo.md`](./comparative/mojo.md) | Mojo | Value ownership and host/kernel safety model |
| [`comparative/vale.md`](./comparative/vale.md) | Vale | Generational references as a checked runtime fallback |
| [`comparative/inko-koka-verona.md`](./comparative/inko-koka-verona.md) | Inko, Koka, Verona | Isolated heaps, effect tracking, and region-based concurrency |

## Primary sources

This directory summarizes primary specifications and documentation rather than
secondary articles:

- Fil-C: <https://fil-c.org/invisicaps.html>,
  <https://fil-c.org/invisicaps_by_example.html>,
  <https://fil-c.org/gimso.html>,
  <https://fil-c.org/fugc.html>,
  <https://fil-c.org/compiler.html>,
  <https://fil-c.org/compiler_example.html>,
  <https://fil-c.org/documentation.html>,
  <https://fil-c.org/meet_fil.html>,
  <https://github.com/pizlonator/fil-c/blob/deluge/Manifesto.md>
- Google Sanitizers: <https://github.com/google/sanitizers> and wiki pages
  (AddressSanitizer, AddressSanitizerAlgorithm, MemorySanitizer,
  AddressSanitizerLeakSanitizer, ThreadSanitizerCppManual)
- Clang docs: <https://clang.llvm.org/docs/index.html>,
  <https://clang.llvm.org/docs/HardwareAssistedAddressSanitizerDesign.html>,
  <https://clang.llvm.org/docs/UndefinedBehaviorSanitizer.html>,
  <https://clang.llvm.org/docs/ControlFlowIntegrity.html>,
  <https://clang.llvm.org/docs/BoundsSafety.html>
- Hardware: CHERI (Cambridge), Morello (Arm), MTE (Arm developer docs), HWASAN
  paper (arXiv 1802.09517), Intel LAM, SPARC ADI
- Background literature: SoftBound (PLDI 2009), CETS, Dijkstra concurrent GC,
  Doligez-Leroy-Gonthier, Fiji VM, Schism

Each file links its external URLs inline. These are study notes, not
authoritative references for external projects.

## The contract in one paragraph

A7 aims to prove at compile time that memory bugs cannot occur, so the emitted
Zig encodes that proof without runtime checks or traps.

[`05-for-a7.md` §4.8](./05-for-a7.md#48-codegen-discipline--what-the-emitted-zig-must-look-like)
defines the operational check:

1. Scan emitted Zig across all examples and fail if `@panic`, `@trap`,
   `__builtin_trap`, or unannotated `unreachable` appears.
2. Build everything with `zig build-exe -O ReleaseFast`.
3. Run the corpus and expect zero crashes.

> Status note (2026-09-16): plan gate G3 tracks programs that still emit
> trapping Zig in Debug or undefined behavior in ReleaseFast (`u8` overflow on
> `+=`, `i8` `-128 / -1`, out-of-range shift counts). The check above does not
> pass today; G9 decides the release profile.

## Quick recommendations

1. A7's type system already excludes `inttoptr`, unrestricted unions,
   recursion, and pointer arithmetic in favor of slices, avoiding most issues
   targeted by Fil-C and C sanitizers.
2. Static checks and typed error values cover nullability, use-after-free, slice
   bounds, division by zero, and allocation failure. Under L5, integer `+`,
   `-`, and `*` wrap instead of failing statically. Stack overflow still has no
   computable model ([codex-review.md](./codex-review.md)).
3. The compiler must discharge safety obligations before lowering so disabling
   Zig runtime checks with `-O ReleaseFast` changes no observable behavior.
4. A7 does not need software capabilities for pointer forgery because the
   language forbids forgery.
5. Hardware flags (PAC, BTI, CET) harden linked C libraries and the OS kernel
   alongside A7's static guarantees.

See [`05-for-a7.md` §5](./05-for-a7.md#5-phased-plan-zero-runtime-error-ordering)
for the build order and [`06-compile-time-safety.md`](./06-compile-time-safety.md)
for the catalog of static techniques.