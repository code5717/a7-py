---
title: Compiler
nav: Compiler
group: Reference
summary: CLI modes, flags, doctor capabilities JSON, schema 3.0 diagnostics, artifacts, exit codes, timings, and the Zig boundary.
order: 31
---

# Compiler

The CLI entry point is `a7.cli:main`. Run `uv run a7` from a synced checkout,
or use the equivalent `uv run python main.py` wrapper. Zig is the only public
backend. File-first commands emit Zig source, while `build` and `run` also
invoke Zig 0.17.1.

## Pipeline

1. Read the input source.
2. Tokenize it into literals, identifiers, keywords, and punctuation.
3. Parse tokens into an abstract syntax tree.
4. Resolve names and imports, including file-backed modules.
5. Check types and validate language rules, including the source recursion ban.
6. Plan and discharge safety obligations for risky operations.
7. Preprocess the AST for backend emission.
8. Emit one combined Zig file.
9. For `build` and `run`, invoke Zig to build a native binary.
10. For `run`, execute the binary.

File-first compilation and `check` stop before the native build. A7 compilation
success alone does not guarantee that Zig can build or run the output. The
[example verifier](https://github.com/code5717/a7-py/blob/master/scripts/verify_examples_e2e.py)
tests compilation, Zig builds, and stdout fixtures together.

## Workflow commands

| Command | Behavior |
| --- | --- |
| `a7 --version` | Print the installed package version. |
| `a7 doctor [--format FORMAT]` | Report package, Python, platform, and Zig versions (`json` adds capabilities). |
| `a7 check FILE [--format FORMAT] [--lib] [--timings]` | Run the full A7 frontend without writing files or requiring Zig. |
| `a7 build FILE [--output PATH] [--profile PROFILE] [--timings]` | Build a native executable, defaulting to `./<source-stem>`. |
| `a7 run FILE [--profile PROFILE] [--timings] -- [ARGS]` | Build a temporary executable and run it in the caller's working directory. |

### `check` and `doctor`

`check` emits human output by default or `--format json`. Entry files must
define `main :: fn()` with no parameters or return value; missing `main` exits
with code 6 and suggests `--lib`. `check --lib` checks library files without an
entry point, and imported modules never need `main`. `--timings` reports stage
wall times (`tokenize`, `parse`, `semantic`, `safety`, `codegen`), and `build`
and `run` add the Zig `build-exe` step. JSON payloads include `stages.*.ms`
whenever a stage ran, without changing emitted Zig.

`doctor` exits with code 2 when Zig is missing, its version is not `0.17.1`, or
the host falls outside the V1 qualification target (Linux x86_64, Python 3.13).
`a7 doctor --format json` still prints discovery metadata on exit 2: commands,
modes, backends, profiles, exit codes, flags, and short aliases. Prefer long
flags in scripts; `-o`, `-v`, and `-h` remain accepted.

### `build` and `run`

Both native commands require Zig 0.17.1 on `PATH`. The default profile is
`debug` (Zig Debug). `release` selects Zig `ReleaseSafe` with runtime checks
enabled, and `fast` selects Zig `ReleaseFast` with Zig safety checks disabled.
No profile closes open alias or lifetime safety gaps.

`build` writes its new binary before replacing an existing executable, so a
failed Zig build leaves the old binary intact. Output paths cannot overwrite an
A7 source file, an imported module, a filesystem alias of either, or a
directory.

`run` forwards arguments after `--` to the compiled process and returns its exit
status (signal termination maps to `128 + signal` on Unix). This is a process
boundary only: A7 `main` takes no arguments or return value, and the standard
library has no argument-reading API yet.

## Legacy CLI modes

| Mode | Work performed | Default written artifact |
| --- | --- | --- |
| `compile` | Full A7 pipeline and Zig emission | Input path with `.zig` suffix |
| `tokens` | Tokenize only | None |
| `ast` | Tokenize and parse | None |
| `semantic` | Parse and run semantic passes | None |
| `pipeline` | Full A7 pipeline including codegen | None |
| `doc` | Full A7 pipeline and documentation report | Input path with `.md` suffix |

`compile` is the default mode. `pipeline` writes a documentation report only
when `--doc-out` is passed. Passing `semantic` mode does not establish backend
support.

## Legacy flags

| Argument | Accepted values and behavior |
| --- | --- |
| `file` | Required input `.a7` source path |
| `--mode` | `compile`, `tokens`, `ast`, `semantic`, `pipeline`, `doc` |
| `--format` | `human` (default) or `json` |
| `--output`, `-o` | Zig output path; valid only in `compile` mode (prefer `--output`) |
| `--doc-out PATH` | Markdown report path in `compile`, `pipeline`, or `doc` modes |
| `--doc-out auto` | Replace the input suffix with `.md` |
| `--backend` | `zig` (default); unknown backends fail |
| `--verbose`, `-v` | Show detailed compiler output in human format (prefer `--verbose`) |
| `--timings` | Report per-stage wall times; JSON includes `stages.*.ms` |
| `--help`, `-h` | Show CLI usage, modes, exit codes, and short aliases |

```bash
uv run a7 examples/001_hello.a7 --mode tokens
uv run a7 examples/001_hello.a7 --mode ast --format json
uv run a7 examples/001_hello.a7 --mode semantic
uv run a7 examples/001_hello.a7 --mode pipeline --format json --timings
uv run a7 examples/001_hello.a7 --output /tmp/hello.zig
uv run a7 examples/001_hello.a7 --doc-out /tmp/hello.md
uv run a7 examples/001_hello.a7 --mode doc --doc-out /tmp/hello-report.md
uv run a7 doctor --format json
```

## JSON output

Legacy `--format json` and `check --format json` emit schema version `3.0`.
Check both the process exit code and the payload `exit_code` field. CLI
argument parsing errors write argparse usage text to stderr even when
`--format json` is passed; compiler failures emit JSON with `diagnostics` and
stage-specific exit codes.

| Field | Meaning |
| --- | --- |
| `schema_version` | Payload schema (`3.0`) |
| `mode` | Requested compiler mode |
| `status` | `ok` or `error` |
| `exit_code` | Process exit code for this compiler result |
| `input` | Input path |
| `backend` | Backend name |
| `timing_ms` | Total invocation timing (not a benchmark) |
| `stages` | Reached stages with tokens, AST, semantic results, or generated source; may include `ms` |
| `artifacts` | Files written by this invocation |
| `diagnostics` | Always present (`[]` on success); matches `error.details` with `type`, `code`, `message`, `hint`, `file`, and `span` |
| `error` | Present on failure (`category`, `message`, `details`, `span`, exception type) |
| `layout` | Present with `check --layout --format json`: struct sizes, alignments, and field offsets |

`stages` keys are `tokenize`, `parse`, `semantic`, `safety`, and `codegen` when
reached. For example, a completed `codegen` object holds `output_code` and
`bytes`. When `safety` runs, `semantic.ms` excludes safety wall time, which
appears in `stages.safety.ms`. In `pipeline` mode, `artifacts` is `{}`.

### Doctor JSON

`a7 doctor --format json` emits schema version `1.0` with keys `command`,
`status`, `exit_code`, `version`, `python`, `platform`, `zig`, `qualification`,
and `capabilities`. Agents should read `capabilities` here instead of parsing
`--help`.

## Diagnostics and exit codes

| Code | Meaning | Response |
| --- | --- | --- |
| 0 | Success | Proceed to the next toolchain step if needed. |
| 2 | Usage or toolchain error | Check arguments, output options, and `a7 doctor`. |
| 3 | I/O error | Check file paths, permissions, and output destinations. |
| 4 | Tokenize error | Inspect the reported character or literal. |
| 5 | Parse error | Check syntax at the reported span. |
| 6 | Semantic error | Check types, language rules, or safety obligations. |
| 7 | Codegen or native build error | Check backend limits or Zig diagnostics and save the failing source. |
| 8 | Internal error | Save the source, traceback or JSON payload, and compiler revision for a bug report. |

Diagnostics preserve the originating module's file path and span. Read every
entry in `error.details` rather than only the top-level message. `build` and
`run` map Zig build errors to code 7; after a successful build, `run` returns
the native executable's exit code.

## Artifacts

Output and documentation paths cannot overwrite an input module or one another,
including symlink and hardlink aliases. JSON `artifacts` lists only files written
during the current invocation. Multi-file programs emit one combined Zig file.
The `--mode doc` report summarizes an input program; it is separate from this
site's Markdown documentation.

## Safety stance

- Source recursion is banned: semantic validation rejects direct recursion,
  mutual recursion, and tracked local function-pointer alias cycles.
- Compiler internals use explicit worklists for parsing, type checking, safety
  checks, Zig emission, and AST comparison and display, with a 256-level parser
  nesting limit. The audited recursion allowlists are empty, though external
  Python callbacks inside AST payloads remain outside that structural guarantee.
  See [ARCHITECTURE.md](https://github.com/code5717/a7-py/blob/master/docs/ARCHITECTURE.md).
- Safety checks cover narrowing casts, division and modulo denominators, array
  and slice bounds, nil reference dereferences, and direct use after `del`.
- Executable builds also check the parameterless `main` entry declaration
  against its complete readonly summary and reject proved reachable nil reads
  with exit 6 (`--lib` has no entry root).
- Effectful entries, ordered mutation, general alias tracking, and lifetime
  proofs remain incomplete. These checks do not guarantee memory safety, and
  compilation is not sandboxing. See [memory](/a7-py/docs/language/memory.md) and
  [status](/a7-py/docs/status.md).

## Zig backend

The public backend targets Zig 0.17.1. Keep A7 compilation, Zig build, and
native run results separate when reporting feature status. Use the debug,
release, and fast builders on [Release](/a7-py/docs/release.md) to verify
native execution.

Evidence: [CLI arguments](https://github.com/code5717/a7-py/blob/master/a7/cli.py),
[pipeline and JSON schema](https://github.com/code5717/a7-py/blob/master/a7/compile.py),
and [error-stage verifier](https://github.com/code5717/a7-py/blob/master/scripts/verify_error_stages.py).

## Entry points and import cycles

A root `main` function must take no parameters and return no value. Files
without `main` still compile as libraries (`check --lib` or file-first
emission) with no inferred entry point. Circular file imports fail with a
circular-dependency diagnostic.
