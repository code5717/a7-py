---
title: A7 documentation
nav: Overview
group: Getting started
summary: Explicit systems code compiled to Zig.
order: 0
---

# A7

Explicit systems code compiled to Zig. From a [configured checkout](/a7-py/docs/start.md):

```sh
uv run a7 run examples/001_hello.a7
```

Follow the [tour](/a7-py/docs/tour.md), browse the [language reference](/a7-py/docs/language.md), or check [feature support](/a7-py/docs/status.md).

## Pipeline

Python checks the A7 source and emits Zig. Zig 0.17.1 builds the native executable. See [compiler modes](/a7-py/docs/compiler.md#pipeline).

> A7 is not a sandbox. Compiled programs run with your account's permissions. Only compile and execute source you trust.

## Public contract

Each page has a Markdown twin under `/a7-py/docs/`. Use the [topic index](/a7-py/llms.txt), [feature manifest](/a7-py/docs/manifest.json), or [full corpus](/a7-py/llms-full.txt).
