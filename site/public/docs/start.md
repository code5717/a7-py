---
title: Get started
nav: Get started
group: Getting started
summary: Install the compiler, compile your first program, and diagnose setup failures.
order: 1
---

# Get started

## Requirements

- Python 3.13 or newer.
- [uv](https://docs.astral.sh/uv/) for the Python environment.
- [Zig 0.17.1](https://ziglang.org/download/) on `PATH` to build native programs.
- Git to clone the repository.

A7 emits Zig source. `check` runs the full frontend without writing files or
calling Zig, while `build` and `run` invoke Zig 0.17.1. Native qualification
targets Linux x86_64 with Python 3.13. Bun is only needed if you edit the
[documentation site](/a7-py/docs/project.md).

## Install

```bash
git clone https://github.com/code5717/a7-py.git
cd a7-py
uv sync
uv run a7 --version
uv run a7 doctor
```

Run these commands from the `a7-py` repository root. `zig version` should print
`0.17.1`, the toolchain pinned by release gates. The release workflow attaches
artifacts to GitHub releases and does not publish to a package registry.

## First compile

`examples/001_hello.a7` contains:

```a7
io :: import "std/io"

main :: fn() {
    io.println("Hello, World!")
}
```

Check and run it:

```bash
uv run a7 check examples/001_hello.a7
uv run a7 run examples/001_hello.a7
```

Expected output:

```text
Hello, World!
```

Build and keep a native executable:

```bash
uv run a7 build examples/001_hello.a7 --output hello
./hello
```

`build` defaults to the `debug` profile. Pass `--profile release` for Zig
`ReleaseSafe` (runtime checks enabled) or `--profile fast` for Zig `ReleaseFast`
(Zig safety checks disabled). Alias and lifetime checks have gaps across every
profile, so no profile guarantees full memory safety.

To emit Zig without building a binary:

```bash
uv run a7 examples/001_hello.a7
# Writes examples/001_hello.zig
```

`uv run python main.py` accepts the same arguments as `uv run a7`.

## Language tour

Continue with the [tour](/a7-py/docs/tour.md) or run
[037_language_tour.a7](https://github.com/code5717/a7-py/blob/master/examples/037_language_tour.a7):

```bash
uv run a7 run examples/037_language_tour.a7
```

## Useful modes

Pass `--mode semantic` to stop after semantic checks, `--mode pipeline` to run
codegen without writing files, or `--format json` for machine-readable output.
None of these invoke Zig.

- `a7 check FILE --format json`: validates the full pipeline without writing files.
- `a7 doctor --format json`: lists supported commands, modes, backends, exit codes, and flags.
- `a7 run FILE -- ARGS`: forwards `ARGS` to the compiled process and returns its exit code.

A7 `main` has no parameters or return value, and the standard library has no
argument-reading API yet. Prefer long flags in scripts. See
[Compiler](/a7-py/docs/compiler.md) for all CLI options.

## Common setup failures

| Symptom | Check |
| --- | --- |
| `uv` not found | Install uv and reopen the terminal so `PATH` updates apply. |
| Python version cannot be resolved | Install Python 3.13 or newer with uv or your system package manager, then rerun `uv sync`. |
| `a7` not found | Run `uv sync` in the repository root and invoke `uv run a7`. |
| Input file cannot be read | Check the working directory and source path. Compiler exit code 3 reports an I/O failure. |
| `zig` not found | Install Zig 0.17.1 and add its directory to `PATH`. |
| Generated code fails with another Zig version | Check `zig version`; the supported toolchain is `0.17.1`. |
| Compilation succeeds with no executable | `a7 FILE` emits `.zig` source only. Use `a7 build FILE` or `a7 run FILE` for a native binary. |
| A7 rejects a specification example | Check its [feature status](/a7-py/docs/language.md) and diagnostic stage before assuming support. |

## Verify locally

Compile, build, run, and check every checked-in example against its expected
output fixture:

```bash
uv run python scripts/verify_examples_e2e.py
```

Contributor and release checks are on [Project](/a7-py/docs/project.md) and
[Release](/a7-py/docs/release.md). Source files:
[README](https://github.com/code5717/a7-py/blob/master/README.md),
[001_hello.a7](https://github.com/code5717/a7-py/blob/master/examples/001_hello.a7),
and [001_hello.out](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/001_hello.out).
