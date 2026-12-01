---
title: A7 documentation
nav: Overview
group: Getting started
summary: An experimental systems language that compiles to Zig and native programs.
order: 0
---

# A7

A7 checks `.a7` source in Python, emits one Zig file, and builds a native program
with Zig 0.17.1. Start below, then read the tour or the language reference.

## Start in two minutes

From a [configured checkout](/a7-py/docs/start.md), check and run the hello
example:

```bash
uv run a7 check examples/001_hello.a7
uv run a7 run examples/001_hello.a7
```

Expected output:

```text
Hello, World!
```

Executable programs import modules such as `std/io` and define a parameterless
`main :: fn()`. `check` validates without writing files, and `run` builds and
runs a temporary binary. Run `uv run a7 build examples/001_hello.a7 -o hello` to
keep the executable, or `uv run a7 examples/001_hello.a7` to emit Zig source
only. If setup fails, match the symptom in
[Get started](/a7-py/docs/start.md#common-setup-failures) before retrying.

## Pipeline

1. A7 source enters the Python compiler.
2. The compiler checks syntax, types, language rules, and safety obligations.
3. The compiler writes Zig source.
4. The separate Zig toolchain builds a native binary.
5. Your operating system runs that binary.

The boundary is the generated `.zig` file. See the expanded
[compiler pipeline](/a7-py/docs/compiler.md#pipeline).

## Read order

- [Get started](/a7-py/docs/start.md): install the toolchain, compile a program, and fix setup failures.
- [Tour](/a7-py/docs/tour.md): learn core syntax through short runnable excerpts.
- [Examples](/a7-py/docs/examples.md): browse checked-in programs and their expected output.
- [Language reference](/a7-py/docs/language.md): check exact syntax, types, and compiler rules.
- [Standard library](/a7-py/docs/stdlib.md): read supported `std/io` and `std/math` calls.
- [Compiler](/a7-py/docs/compiler.md): use CLI modes, build profiles, JSON output, and exit codes.
- [Status](/a7-py/docs/status.md): check known gaps and planned work before choosing A7.
- [Agent usage](/a7-py/docs/agent-usage.md): retrieve Markdown twins and structured metadata.

## Experimental status

A7 is pre-1.0. A passing example does not prove that similar programs work.
Source recursion is rejected. Generic specialization, module typing, integer
overflow rules, reference aliasing, and lifetime checks all have open limits.
Tensors, automatic memory management, and concurrency are not implemented yet.
Read [Status](/a7-py/docs/status.md) before starting a project in A7.

> A7 is not a sandbox. Compiled programs run with your account's permissions.
> Only compile and execute source you trust.

## Repository docs

[README](https://github.com/code5717/a7-py/blob/master/README.md) and the
[release checklist](https://github.com/code5717/a7-py/blob/master/docs/RELEASE.md)
are the authoritative guides for CLI usage and builds. The
[specification](https://github.com/code5717/a7-py/blob/master/docs/SPEC.md)
describes language semantics, while
[STATUS.md](https://github.com/code5717/a7-py/blob/master/docs/STATUS.md)
records implementation gaps. Reference pages qualify specification claims
against current compiler evidence; research proposals are not implemented features.

## Public contract

Every page has a Markdown twin at `/a7-py/docs/*.md`, including nested language
topics. Agents should start at [llms.txt](/a7-py/llms.txt), read the
[manifest](/a7-py/docs/manifest.json) for page and feature metadata, or fetch the
[full corpus](/a7-py/llms-full.txt) when the whole site is needed.
