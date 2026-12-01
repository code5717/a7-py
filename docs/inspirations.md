# Language inspirations

This index catalogs ideas A7 studied in other languages and systems, linking
each to its research record and stating its current A7 status. Updated
2026-10-17.

The [decision ledger](plan/decisions.md) owns approvals, while
[SPEC.md](SPEC.md) and [STATUS.md](STATUS.md) describe implemented behavior
and open gaps. Research recommendations, example syntax, and upstream benchmark
numbers do not establish A7 behavior. Linked reports retain their original
dates and verification boundaries.

## Direct influences and current decisions

| Language | Idea relevant to A7 | A7 disposition and evidence |
| --- | --- | --- |
| Zig | Native backend, explicit layout, compile-time evaluation, native integration, and strict floats | L21, L22, and L41 retain Zig as the backend. A7 does not adopt Zig's manual memory model. See [backend opportunities](plan/research/zig-free-features.md), [safety comparison](lang-safety/comparative/zig.md), and [GPU research](research/2026-10-07-zig-gpu-support.md). L75 defers GPU execution. |
| Odin | Wrapping arithmetic, exact-fit untyped constants, module organization, and data-oriented design | L5 adopts wrapping arithmetic; L47 adopts contextual exact fitting. A7 defines its own file-module contract. See [constants](plan/research/global-constants-2026-09-20.md), [modules](plan/research/modules-odin-zig-go.md), and [ownership comparison](plan/research/ownership-zig-odin-glm.md). |
| Jai | Predictable data layout, performance focus, compile-time execution, and live development | L15 adopts the performance direction without Jai's memory or metaprogramming contract. See [ownership comparison](plan/research/ownership-zig-odin-glm.md) and the [language-facilities programme](plan/research/language-facilities/README.md). |
| C | Performance and memory baseline, explicit layouts, native ABI, and IEEE floats | L16 and L38 keep numerical and per-workload measurement baselines. [Goose preparation](plan/packets/P-GOOSE-direction.md) defers C export while keeping C benchmark controls; native integration goes through Zig. |
| Python | Low user effort, no manual memory bookkeeping, and bootstrap compiler | L17 and L19 set the usability goal. Python implements the current bootstrap compiler; L73 requires A7 self-hosting before V1 publication. See [architecture](ARCHITECTURE.md) and [bootstrap proposal](plan/packets/P-BOOTSTRAP-parity.md). Python runtime semantics do not apply to A7. |
| Goose | Inferred lifetime roots, data stacks, stable growth, compact ADTs, relative references, destination construction, nonlocal returns, isolated workers, and static callbacks | L77 authorizes research and preparation. The [pinned study](plan/research/goose-2026-10-17.md) and [preparation packet](plan/packets/P-GOOSE-direction.md) define boundaries and experiments. No production memory mechanism, new syntax, C output, or TinyCC backend is selected. |

## Safety, ownership, and storage reuse

[Lobster lessons for A7](plan/research/lobster-2026-10-17.md) examines automatic
borrowing with runtime reference counting, ownership specialization, inline
values, non-escaping callbacks, string construction, and isolated workers. Its
documented alias limits and cycle handling guide adversarial tests. It selects
no memory mechanism or syntax, and upstream performance claims are unverified
for A7.

The older [comparative studies](lang-safety/comparative/README.md) contain
recommendations superseded by later ledger decisions. They do not authorize
parameter-mode syntax, replacing stored references, removing `del`, or changing
wrapping arithmetic.

| Language or family | Ideas examined | Research and limits |
| --- | --- | --- |
| Rust | Ownership, lifetime and alias checks, sum types, safe interfaces, and explicit errors | [Safety study](lang-safety/comparative/rust.md). A7 does not adopt Rust lifetime syntax or exclusivity rules. |
| Ada and SPARK | Distinct and ranged types, contracts, proof obligations, packages, generics, and tasking | [Safety study](lang-safety/comparative/ada.md), [whole-language study](lang-safety/comparative/ada-deep-dive.md). Refinement and proof proposals stay separate from A7's approved arithmetic. |
| Hylo | Mutable value semantics, ownership, and parameter access modes | [Study](lang-safety/comparative/hylo.md). Comparative study only; A7 does not adopt its value or parameter model. |
| Swift | Borrowing, consuming values, exclusivity, and reference-counting tradeoffs | [Study](lang-safety/comparative/swift.md). No parameter modes or ARC policy selected. |
| Cyclone | Safe-C design and region inference | [Study](lang-safety/comparative/cyclone.md). Historical design input, not A7 migration or performance evidence. |
| Austral | Linear ownership and a constrained borrow system | [Study](lang-safety/comparative/austral.md). User-visible linear syntax is not adopted. |
| Vale | Generational references and checked lifetime access | [Study](lang-safety/comparative/vale.md). Candidate tradeoff between static restrictions and runtime checks. |
| Pony | Reference capabilities, actors, and transfer between isolated workers | [Study](lang-safety/comparative/pony.md). A7's [concurrency proposal](plan/packets/P-CON-structured-tasks.md) needs its own lifecycle and channel contract. |
| Inko and Verona | Isolated storage and region-based concurrency | [Combined study](lang-safety/comparative/inko-koka-verona.md). Historical comparisons; neither runtime is selected. |
| Carp | Inferred ownership, allocation control, and storage reuse | [Report](plan/research/memory/languages/carp.md), [correction](plan/research/memory/languages/carp-verify.md). Read the correction alongside the report. |
| Koka | Effects, Perceus reference counting, and reuse analysis | [Report](plan/research/memory/languages/koka.md), [reuse synthesis](plan/research/memory/reuse-languages.md). Compile-time RC placement still requires runtime uniqueness checks. |
| Lean 4 | Reference counting, uniqueness, and functional value reuse | [Report](plan/research/memory/languages/lean4.md). Based on paper sources; establishes no A7 performance result. |
| Roc | Uniqueness, reuse, abilities, and app/platform separation | [Memory report](plan/research/memory/languages/roc.md), [language sweep](research/language-needs/11-language-sweep-nim.md). Older implementation claims need version checks before adoption. |
| Clean | Uniqueness typing and specialization tradeoffs | [Reuse synthesis](plan/research/memory/reuse-languages.md). Comparative note only. |
| MLKit and ML family | Region inference and static vs. dynamic storage | [Functional-memory fact check](plan/research/memory/functional-memory-fact-check.md), [supplied comparison](plan/research/memory/gemini-comparison.md). The supplied comparison leaves MLKit unverified. |
| Kotlin, TypeScript, C#, and Crystal | Flow-sensitive narrowing, null-state tracking, and definite assignment | [Narrowing comparison](lang-safety/narrowing.md), [compile-time knowledge](lang-safety/compile-time-knowledge.md), [definite assignment](lang-safety/06-compile-time-safety.md#1-definite-assignment--flow-analysis). Motivate proof rules without establishing current A7 coverage. |
| OCaml, Haskell, and Scala | Sum types, exhaustive matching, and functional representations | [Compile-time safety techniques](lang-safety/06-compile-time-safety.md). Concept comparisons only. |
| Liquid Haskell, F*, and Dafny | Refinement predicates and solver-backed verification | [Narrowing research](lang-safety/narrowing.md), [compile-time safety techniques](lang-safety/06-compile-time-safety.md). Select no solver dependency or refinement syntax. |
| Idris | Dependent types and indexing guarantees | [Compile-time safety techniques](lang-safety/06-compile-time-safety.md). External recursive examples do not relax A7's recursion ban. |

## Errors, generics, and compile-time programming

| Language or family | Ideas examined | Research and disposition |
| --- | --- | --- |
| Rust and Eros | Typed errors, error-set composition, propagation widening, and diagnostic context | [Error-set composition](plan/research/consuming-results.md#error-set-composition-research-october-9) discusses Dillon McMahon's [post](https://mcmah309.github.io/posts/the-missing-piece-in-rust-error-handling/). L68 retains `Result`/`Option`; composition and representation costs remain proposals. Eros is a library. |
| Go | Constant typing, declaration order, and package alternatives | [Constants comparison](plan/research/global-constants-2026-09-20.md), [module comparison](plan/research/modules-odin-zig-go.md). A7 chose file modules and local imports without Go's runtime model. |
| D | Template constraints, specialization, CTFE, ranges, and allocation auditing | [D study](research/language-needs/12-language-d.md). Advisory report; "adopt" notes there are not decisions. |
| Nim | Structural generic constraints, macros/templates, and memory alternatives | [Language sweep](research/language-needs/11-language-sweep-nim.md). Claims and syntax sketches need primary-source checks before implementation. |
| Gleam | Typed results, callback error flow, and a small core | [Language sweep](research/language-needs/11-language-sweep-nim.md). Proposed error spellings are not A7 syntax. |
| Hare | Tagged error values and a restrained compiler/backend | [Language sweep](research/language-needs/11-language-sweep-nim.md). Adopts neither manual allocation nor profile-dependent safety. |
| V | Error propagation, fallback blocks, reflection, and automatic-freeing tradeoffs | [Language sweep](research/language-needs/11-language-sweep-nim.md). Research topics, not verified guarantees. |
| C++ and Terra | Compile-time execution, specialization, and layout control | [Language-facilities programme](plan/research/language-facilities/README.md). Listed reports are planned, not completed research. |

The [conversion study](lang-safety/conversions.md) compares conversion syntax
across Kotlin, Rust, Python, JavaScript, Swift, and other languages. Its
`number`/`int` examples predate A7's explicit-width decisions and do not reflect
current syntax.

## Lisp family and live programming

The [Lisp-family study](plan/research/lisp-family-2026-10-17.md) reviews primary
sources for macros, compilation phases, conditions and restarts, live images,
typing, and runtime costs. It recommends binding-aware internal transformations,
explicit phase dependencies, and reproducible tooling experiments. It selects
no Lisp syntax or runtime, and executed no Lisp implementations.

| Language or system | Ideas recorded | Evidence boundary |
| --- | --- | --- |
| Common Lisp and SBCL | Conditions/restarts, form-transforming macros, native compilation, and saved images | [Lisp-family study](plan/research/lisp-family-2026-10-17.md). SBCL shows native compilation can coexist with conditions; A7 would need explicit runtime and cleanup contracts. |
| Scheme and Guile | Hygienic macros, tail calls, compiler passes, and foreign rooting | [Lisp-family study](plan/research/lisp-family-2026-10-17.md). Guile's runtime is implementation-specific; proper tail calls do not relax A7's recursion ban. |
| Racket and Typed Racket | Binding-aware syntax objects, phase-separated imports, occurrence typing, and typed/untyped boundaries | [Lisp-family study](plan/research/lisp-family-2026-10-17.md). Separates hygiene, type-aware rewriting, and typed macro interfaces. |
| Clojure | Persistent values, transient builders, explicit state, and transactional updates | [Lisp-family study](plan/research/lisp-family-2026-10-17.md). Cost and behavior depend on JVM services, GC, and retry semantics. |
| Emacs Lisp | Live evaluation, editor integration, and native compilation in a host runtime | [Lisp-family study](plan/research/lisp-family-2026-10-17.md). Native code depends on Emacs objects and services. |
| GOOL and GOAL | Domain-specific game tooling and live native development | [Lisp-family study](plan/research/lisp-family-2026-10-17.md). Historical systems; establishes no A7 loader or reload design. |
| Shen, Janet, Fennel, and Hy | Portable cores, embedding, macros, and host-compiler reuse | [Lisp-family study](plan/research/lisp-family-2026-10-17.md). Distinct typing and runtime models; doc review is not qualification. |
| Smalltalk and Self | Images, live objects, and inspection | [Live-environment programme](plan/research/live-environment/README.md) and [claims audit](plan/research/live-environment/00-claims-audit.md). Keeps existing systems separate from proposed A7 tooling. |
| Erlang | Live code reload, process isolation, and remote shell | [Runtime programme](plan/research/runtime-model/README.md), [language-facilities programme](plan/research/language-facilities/README.md). No hot-reload contract adopted. |
| Julia and ISPC | Structure-of-arrays layout and data-parallel programming | [Language-facilities programme](plan/research/language-facilities/README.md). Listed comparisons, not A7 layout experiments. |
| Unison and Hazel | Structural editing, incomplete programs, and content-addressed identity | [Language-facilities programme](plan/research/language-facilities/README.md), [live-environment programme](plan/research/live-environment/README.md). Research agenda where detailed reports are absent. |

Light Table, Eve, Sketch-n-Sketch, Glamorous Toolkit, MPS, Observable, and
Jupyter appear in [live-environment records](plan/research/live-environment/README.md).
Their mention does not establish an A7 editor, notebook, or image runtime.

## Parallelism, tensors, and hardware languages

| Language or system | Ideas examined | Research and disposition |
| --- | --- | --- |
| Bend | Parallel evaluation and specialized execution costs | [Bend 2 study](lang-safety/comparative/bend.md), [A7 assessment](plan/research/bend-for-a7.md). Separate from older Bend/HVM2 notes in the [GPU sweep](research/language-needs/21-small-lang-gpu.md). |
| Mojo | Ownership, specialization, and host/kernel numerical boundary | [Safety study](lang-safety/comparative/mojo.md), [GPU sweep](research/language-needs/21-small-lang-gpu.md). Selects no Mojo compiler or runtime component. |
| Futhark | Restricted array programs, parallel transforms, and CPU/GPU targets | [GPU sweep](research/language-needs/21-small-lang-gpu.md). Optimizer ideas are advisory; L75 defers GPU execution. |
| WGSL, CUDA, and kernel APIs | Explicit host/device boundaries and restricted device code | [Zig GPU study](research/2026-10-07-zig-gpu-support.md), [GPU interface research](research/language-needs/19-gpu-interface.md). Shader or kernel APIs do not select an A7 backend. |
| Haskell/Clash and Scala/Chisel | Hardware construction, elaboration, and synthesizable subsets | [Software-to-hardware study](plan/research/hardware-export/01-software-to-hardware.md). RTL generation differs from native compilation and FPGA deployment. |
| Bluespec | Rule-based hardware descriptions | [Software-to-hardware study](plan/research/hardware-export/01-software-to-hardware.md). Primary-source checks remain incomplete. |
| Calyx, Dahlia, and Spatial | Hardware scheduling, sized values, and memory-port constraints | [Software-to-hardware study](plan/research/hardware-export/01-software-to-hardware.md). Specialized IRs and languages, not A7 dependencies. |
| Halide | Separating algorithm from schedule and partitioning CPU/FPGA work | [Software-to-hardware study](plan/research/hardware-export/01-software-to-hardware.md). Historical measurements apply to their named hardware, not A7. |
| OpenCL | Explicit kernels and host/accelerator partitioning | [Software-to-hardware study](plan/research/hardware-export/01-software-to-hardware.md), [GPU sweep](research/language-needs/21-small-lang-gpu.md). Establishes no A7 device execution. |
| SpinalHDL and Python/Amaranth | Host-language programs that build hardware descriptions | [Software-to-hardware study](plan/research/hardware-export/01-software-to-hardware.md). That report marks both descriptions as unverified analogies. |
| Verilog, SystemVerilog, and VHDL | Circuit descriptions and hardware output formats | [Hardware-export programme](plan/research/hardware-export/README.md). Selects no A7 hardware export. |

JAX, PyTorch, and TensorFlow are framework comparisons in the
[AI framework study](plan/research/ai-frameworks-codex.md) and
[autodiff transitions](plan/research/autodiff-transitions.md). LLVM, MLIR,
Cranelift, and QBE are covered in the [IR programme](plan/research/ir/README.md)
and [runtime programme](plan/research/runtime-model/README.md). The
[SIMD/vector study](research/language-needs/17-simd-vectors.md) compares Zig,
Odin, Rust, and Mojo vector interfaces; vector widths, portability, and
reductions still need A7 contracts.

## Maintaining this index

When an external language or system informs A7 design, add its idea, a link to
the study or primary source, and its A7 disposition here. Link to detailed
reports instead of duplicating them. Mark planned studies as planned, keep
corrections and version limits intact, and update dispositions when the
decision ledger changes. Implementation progress belongs in Status and the
delivery roadmap.