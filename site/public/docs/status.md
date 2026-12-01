---
title: Implementation status
nav: Status
group: Project
summary: Current support, known compiler gaps, and planned work.
order: 40
---

# Implementation status

A7 is experimental and pre-1.0. Native builds target Zig 0.17.1 on Linux
x86_64 with Python 3.13. A passing example suite does not prove full
specification compliance or complete memory safety. The authoritative gap list
lives in [docs/STATUS.md](https://github.com/code5717/a7-py/blob/master/docs/STATUS.md).

## Current surface

| Area | Status | Qualification |
| --- | --- | --- |
| Zig source emission | supported | Only public backend; targets Zig 0.17.1. |
| Primitive values, functions, loops, structs | supported | See the language reference and runnable examples for restrictions. |
| References and explicit allocation | limited | Nil guards, tracked fields, joined-allocation field nil/deletion tracking, `ref` union `match` checks, and `implicit_ref_args` non-heap `del` rejections exist; full lifetime guarantees are incomplete. |
| Generic functions and structs | limited | Simple top-level specialization works; call-chain propagation is incomplete. |
| File modules | limited | Separate file scopes, qualified declarations, and underscore privacy emit one combined Zig file; import aliases stay local. |
| Fixed arrays and slices | limited | Bounds checking exists; `new [N]T` heap fixed-array allocation is rejected. |
| `std/io` and `std/math` | limited | Registered calls only; see exact signatures and limits. |
| Source recursion | unavailable | Rejected by semantic validation; use iterative algorithms. |

Implemented compiler behavior also includes:

- **Exact-fit constants and numeric precision**: exact arithmetic with
  destination fitting enforces SPEC Appendix C growth, work, retention, and
  depth limits. Integer literal/range overlap checks preserve precision beyond
  `2^53`. Constant float `%` matches runtime truncation toward zero with the
  dividend's sign.
- **Control flow and scopes**: `else if` arms preserve separate lexical scopes
  and parent bindings after shadowing. Unlabeled `break` and `continue` in
  `match` arms target the enclosing loop, and reversed constant match ranges
  exit 6. Labeled loops with untargeted labels omit unused Zig labels.
- **Indexed guards and array references**: reference-to-fixed-array indexing
  supports primitive element reads and writes when bounds and non-nil checks
  pass. Single-return Boolean functions and eligible local Boolean cells feed
  indexed guard facts (true or unknown guards with `nil` reject at exit 6).
- **Tooling**: `a7 check FILE --layout` reports struct offsets, size, and
  cache-line layout matching Debug and ReleaseSafe binaries. `scripts/bench_perf.py`
  supports pinned regression gating (`--gate`) and report-only runs.

## Work and verification

The [delivery roadmap](https://github.com/code5717/a7-py/blob/master/docs/plan/delivery-roadmap.md)
and [STATUS.md](https://github.com/code5717/a7-py/blob/master/docs/STATUS.md)
track active work. All audited compiler AST traversals use explicit worklists
with an empty recursion allowlist, and deep pipeline tests run at Python
recursion limit 100. A7 source recursion remains banned at compile time.

## Known gaps

| Topic | Current restriction | Reference |
| --- | --- | --- |
| Modules | Selected imports bind public names; `using import` rejects with alias guidance; overlong paths fail at exit 3. Parsed import forwarding exits 6; multi-dot type/literal syntax keeps parser exit 5. | [Modules](/a7-py/docs/language/modules.md) |
| Numeric operations | Integer `+`, `-`, and `*` wrap. Runtime shifts are checked; signed min-value `/`, unary `-`, and `math.abs` wrap. | [Operators](/a7-py/docs/language/operators.md) |
| Unions | Tagged-union payload matching works; complete discriminant proofs remain unfinished. | [Aggregate types](/a7-py/docs/language/aggregate-types.md) |
| Memory | Full `ref`/`del` alias behavior and ownership/lifetime guarantees remain incomplete. | [Memory](/a7-py/docs/language/memory.md) |
| Generics | Concrete initializers, nested array arms, `$N` literals/inference/forwarding, arity and `$T + $U` / unsigned-negation checks, generic `string`-payload `match` guards, uncalled/imported generic escape rejections, and immutable same-file/imported/global aliases are checked. Mutable, captured, and aggregate callback origins remain incomplete. | [Generics](/a7-py/docs/language/generics.md) |
| Functions | Multiple returns, destructuring, and user variadics are cut (parse exit 5 / semantic exit 6). | [Functions](/a7-py/docs/language/functions.md) |
| Standard library | Prelude `Option`/`Result` and registered `std/io` and `std/math` calls work. Collections and `std/mem`/`std/string` remain unavailable. | [Standard library](/a7-py/docs/stdlib.md) |

Open compiler gaps tracked for V1 include:

- **Alias and lifetime safety**: the executable entry check evaluates only a
  complete readonly summary of parameterless `main` (`--lib` has no entry
  root). Implicitly borrowed non-heap `del` (`implicit_ref_args`),
  joined-allocation `b.ptr = nil` alias invalidation, and joined-allocation
  `del b.ptr` on selected fields are rejected, while effectful entries,
  broader loop/callee field-alias tracking, stack-escape rejection, direct
  stack or inline `del`, and general lifetime proofs remain incomplete. See the
  [safety contract](https://github.com/code5717/a7-py/blob/master/docs/SAFETY_CONTRACT.md).
- **Language restrictions**: scalar-filled fixed arrays, direct `string.len`
  access, runtime generic dispatch, and closure capture lowering remain rejected
  or incomplete.
- **Safety and indexing edges**: unresolved nil-call conditions, effectful
  indices, selected reference-array fields, `ref` slicing, and general
  reference-element ownership remain incomplete.

See [recorded checks](https://github.com/code5717/a7-py/blob/master/site/docs/content-verification.md)
for probe outputs and exact diagnostics.

## Planned work

V1 publication requires core language and automatic memory, standard libraries
and tooling, structured concurrency, CPU AI, actual GPU execution, and an A7
compiler with self-hosting parity (decision L73). Python remains the bootstrap
compiler while Zig handles generated code and native builds.

- **Automatic memory**: candidate designs are compared in
  [P-MEM-mechanism-selection](https://github.com/code5717/a7-py/blob/master/docs/plan/packets/P-MEM-mechanism-selection.md),
  awaiting ledger approval after L38 measurements.
- **GPU execution**: local Vulkan experiments are deferred to Zig GPU research
  under L75 without waiving the V1 GPU requirement.
- **Compile performance**: `--timings` (`stages.*.ms` in JSON) records rewrite
  baselines for the Zig build hop and frontend passes without parallelizing the
  Python compiler.

See the [delivery roadmap](https://github.com/code5717/a7-py/blob/master/docs/plan/delivery-roadmap.md)
and [decision ledger](https://github.com/code5717/a7-py/blob/master/docs/plan/decisions.md).

## Not currently available

A7 has no package registry, full language server, runtime sandbox, file I/O
module, or network I/O module. Compiler acceptance alone never proves that a
program builds or runs under Zig.

## Interpreting evidence

Reference labels distinguish `supported`, `limited`, `unavailable`, `planned`,
and `unverified` behavior. Evidence links point to compiler code, tests,
fixtures, or explicit status records; a source revision identifies a checkout
and does not certify correctness. See the
[audit index](https://github.com/code5717/a7-py/blob/master/docs/audits/README.md)
for dated investigations and [Release](/a7-py/docs/release.md) for release
gates.
