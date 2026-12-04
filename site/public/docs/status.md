---
title: Implementation status
nav: Status
group: Project
summary: Current support, known compiler gaps, and planned work.
order: 40
---

# Implementation status

A7 is pre-1.0. Native builds target Linux x86_64 with Python 3.13 and Zig 0.17.1.

## Current surface

The compiler emits Zig for primitive values, functions, loops and structs. The [feature manifest](/a7-py/docs/manifest.json) documents restrictions on references, generics, file modules and slices.

## Work and verification

The [implementation status](https://github.com/code5717/a7-py/blob/master/docs/STATUS.md) tracks open compiler work. The [release checks](/a7-py/docs/release.md) cover frontend validation, native builds and execution.

## Known gaps

- [Memory](/a7-py/docs/language/memory.md) checks nil guards and some uses after deletion. General alias, stack-escape and lifetime proofs remain incomplete.
- [Generics](/a7-py/docs/language/generics.md) support top-level specialization. Mutable and captured callback origins remain open.
- [Arrays](/a7-py/docs/language/arrays-strings.md) support fixed storage and slice views. Heap fixed arrays and slicing through array references are rejected.
- [Functions](/a7-py/docs/language/functions.md) have one return value. Source recursion, destructuring and user variadics are unavailable.
- See [modules](/a7-py/docs/language/modules.md), [operators](/a7-py/docs/language/operators.md) and [unions](/a7-py/docs/language/aggregate-types.md) for their individual restrictions.

## Planned work

V1 calls for automatic memory management, a larger standard library, structured concurrency, CPU AI, GPU execution and a self-hosting compiler. The [roadmap](https://github.com/code5717/a7-py/blob/master/docs/plan/delivery-roadmap.md) tracks delivery. The [decision ledger](https://github.com/code5717/a7-py/blob/master/docs/plan/decisions.md) records scope changes.

## Not currently available

A7 has no package registry, full language server or runtime sandbox. The [standard library](/a7-py/docs/stdlib.md) has no file or network I/O modules.

## Interpreting evidence

Each manifest record lists its topic, support level, limits and evidence. A passing example verifies the case it exercises. The [audit index](https://github.com/code5717/a7-py/blob/master/docs/audits/README.md) links dated investigations.
