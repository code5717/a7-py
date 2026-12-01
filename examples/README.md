# A7 examples

Run a checked-in program from the repository root after following the
[quick start](../README.md#quick-start).

```bash
uv run a7 run examples/001_hello.a7
```

## Browse by topic

| Example | What it demonstrates |
| --- | --- |
| [Language tour](037_language_tour.a7) | Core A7 syntax and types in one program |
| [Generics](014_generics.a7) | Generic functions, nested generic structs, and signed and unsigned `where T: Integer` arguments |
| [Tagged unions](016_unions.a7) | Binding payloads in a match |
| [Modules](018_modules.a7) | Importing a public record and function from [geometry.a7](modules/geometry.a7) |
| [Control flow](036_control_flow_edges.a7) | Labeled `break` and `continue` |

The [full example index](../site/public/docs/examples.md#example-index) links
every standalone program and its expected stdout. The fixtures live under
[test/fixtures/golden_outputs](../test/fixtures/golden_outputs/). Files in
[`modules/`](modules/) are imported helpers.

## Verify examples

The end-to-end verifier emits Zig, checks the generated syntax, builds and runs
each program, and compares stdout against its fixture. The rejected-example
tests check the diagnostics listed in the [manifest](rejected/manifest.json).

```bash
uv run python scripts/verify_examples_e2e.py
uv run pytest test/test_rejected_examples.py
```

See [release checks](../docs/RELEASE.md#full-release-gate) for artifact builds
and the verification steps that run in CI.
