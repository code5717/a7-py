---
title: Examples
nav: Examples
group: Getting started
summary: Browse every checked-in A7 example with source, commands, output fixtures, and related reference topics.
order: 3
---

# Examples

Each row links a checked-in A7 program to its command and expected stdout
fixture. Run commands from the repository root after
[installation](/a7-py/docs/start.md). The fixture shows expected stdout, not a
guarantee that an unverified checkout passes; the E2E verifier compiles A7,
checks the generated Zig, builds and runs the binary, and compares stdout.

## Run an example

```bash
uv run a7 run examples/001_hello.a7
```

Use `uv run a7 examples/001_hello.a7` to emit `examples/001_hello.zig` without
building. An empty fixture means the program produces no stdout, and compiler
diagnostics are separate from program output. Topic links open the corresponding
language reference page.

## Example index

| Source | Topic | Command | Expected output |
| --- | --- | --- | --- |
| [000_empty.a7](https://github.com/code5717/a7-py/blob/master/examples/000_empty.a7) | [syntax](/a7-py/docs/language/syntax.md) | `uv run a7 run examples/000_empty.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/000_empty.out) |
| [001_hello.a7](https://github.com/code5717/a7-py/blob/master/examples/001_hello.a7) | [syntax](/a7-py/docs/language/syntax.md) | `uv run a7 run examples/001_hello.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/001_hello.out) |
| [002_var.a7](https://github.com/code5717/a7-py/blob/master/examples/002_var.a7) | [declarations](/a7-py/docs/language/declarations.md) | `uv run a7 run examples/002_var.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/002_var.out) |
| [003_comments.a7](https://github.com/code5717/a7-py/blob/master/examples/003_comments.a7) | [syntax](/a7-py/docs/language/syntax.md) | `uv run a7 run examples/003_comments.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/003_comments.out) |
| [004_func.a7](https://github.com/code5717/a7-py/blob/master/examples/004_func.a7) | [functions](/a7-py/docs/language/functions.md) | `uv run a7 run examples/004_func.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/004_func.out) |
| [005_for_loop.a7](https://github.com/code5717/a7-py/blob/master/examples/005_for_loop.a7) | [control flow](/a7-py/docs/language/control-flow.md) | `uv run a7 run examples/005_for_loop.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/005_for_loop.out) |
| [006_if.a7](https://github.com/code5717/a7-py/blob/master/examples/006_if.a7) | [control flow](/a7-py/docs/language/control-flow.md) | `uv run a7 run examples/006_if.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/006_if.out) |
| [007_while.a7](https://github.com/code5717/a7-py/blob/master/examples/007_while.a7) | [control flow](/a7-py/docs/language/control-flow.md) | `uv run a7 run examples/007_while.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/007_while.out) |
| [008_switch.a7](https://github.com/code5717/a7-py/blob/master/examples/008_switch.a7) | [control flow](/a7-py/docs/language/control-flow.md) | `uv run a7 run examples/008_switch.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/008_switch.out) |
| [009_struct.a7](https://github.com/code5717/a7-py/blob/master/examples/009_struct.a7) | [aggregate types](/a7-py/docs/language/aggregate-types.md) | `uv run a7 run examples/009_struct.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/009_struct.out) |
| [010_enum.a7](https://github.com/code5717/a7-py/blob/master/examples/010_enum.a7) | [aggregate types](/a7-py/docs/language/aggregate-types.md) | `uv run a7 run examples/010_enum.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/010_enum.out) |
| [011_memory.a7](https://github.com/code5717/a7-py/blob/master/examples/011_memory.a7) | [memory](/a7-py/docs/language/memory.md) | `uv run a7 run examples/011_memory.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/011_memory.out) |
| [012_arrays.a7](https://github.com/code5717/a7-py/blob/master/examples/012_arrays.a7) | [arrays strings](/a7-py/docs/language/arrays-strings.md) | `uv run a7 run examples/012_arrays.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/012_arrays.out) |
| [013_pointers.a7](https://github.com/code5717/a7-py/blob/master/examples/013_pointers.a7) | [memory](/a7-py/docs/language/memory.md) | `uv run a7 run examples/013_pointers.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/013_pointers.out) |
| [014_generics.a7](https://github.com/code5717/a7-py/blob/master/examples/014_generics.a7) | [generics](/a7-py/docs/language/generics.md) | `uv run a7 run examples/014_generics.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/014_generics.out) |
| [015_types.a7](https://github.com/code5717/a7-py/blob/master/examples/015_types.a7) | [types](/a7-py/docs/language/types.md) | `uv run a7 run examples/015_types.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/015_types.out) |
| [016_unions.a7](https://github.com/code5717/a7-py/blob/master/examples/016_unions.a7) | [aggregate types](/a7-py/docs/language/aggregate-types.md) | `uv run a7 run examples/016_unions.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/016_unions.out) |
| [017_methods.a7](https://github.com/code5717/a7-py/blob/master/examples/017_methods.a7) | [functions](/a7-py/docs/language/functions.md) | `uv run a7 run examples/017_methods.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/017_methods.out) |
| [018_modules.a7](https://github.com/code5717/a7-py/blob/master/examples/018_modules.a7) | [modules](/a7-py/docs/language/modules.md) | `uv run a7 run examples/018_modules.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/018_modules.out) |
| [019_literals.a7](https://github.com/code5717/a7-py/blob/master/examples/019_literals.a7) | [syntax](/a7-py/docs/language/syntax.md) | `uv run a7 run examples/019_literals.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/019_literals.out) |
| [020_operators.a7](https://github.com/code5717/a7-py/blob/master/examples/020_operators.a7) | [operators](/a7-py/docs/language/operators.md) | `uv run a7 run examples/020_operators.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/020_operators.out) |
| [021_control_flow.a7](https://github.com/code5717/a7-py/blob/master/examples/021_control_flow.a7) | [control flow](/a7-py/docs/language/control-flow.md) | `uv run a7 run examples/021_control_flow.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/021_control_flow.out) |
| [022_function_pointers.a7](https://github.com/code5717/a7-py/blob/master/examples/022_function_pointers.a7) | [functions](/a7-py/docs/language/functions.md) | `uv run a7 run examples/022_function_pointers.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/022_function_pointers.out) |
| [023_inline_structs.a7](https://github.com/code5717/a7-py/blob/master/examples/023_inline_structs.a7) | [aggregate types](/a7-py/docs/language/aggregate-types.md) | `uv run a7 run examples/023_inline_structs.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/023_inline_structs.out) |
| [024_defer.a7](https://github.com/code5717/a7-py/blob/master/examples/024_defer.a7) | [memory](/a7-py/docs/language/memory.md) | `uv run a7 run examples/024_defer.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/024_defer.out) |
| [025_linked_list.a7](https://github.com/code5717/a7-py/blob/master/examples/025_linked_list.a7) | [memory](/a7-py/docs/language/memory.md) | `uv run a7 run examples/025_linked_list.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/025_linked_list.out) |
| [026_binary_tree.a7](https://github.com/code5717/a7-py/blob/master/examples/026_binary_tree.a7) | [memory](/a7-py/docs/language/memory.md) | `uv run a7 run examples/026_binary_tree.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/026_binary_tree.out) |
| [027_callbacks.a7](https://github.com/code5717/a7-py/blob/master/examples/027_callbacks.a7) | [functions](/a7-py/docs/language/functions.md) | `uv run a7 run examples/027_callbacks.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/027_callbacks.out) |
| [028_state_machine.a7](https://github.com/code5717/a7-py/blob/master/examples/028_state_machine.a7) | [control flow](/a7-py/docs/language/control-flow.md) | `uv run a7 run examples/028_state_machine.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/028_state_machine.out) |
| [029_sorting.a7](https://github.com/code5717/a7-py/blob/master/examples/029_sorting.a7) | [arrays strings](/a7-py/docs/language/arrays-strings.md) | `uv run a7 run examples/029_sorting.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/029_sorting.out) |
| [030_calculator.a7](https://github.com/code5717/a7-py/blob/master/examples/030_calculator.a7) | [operators](/a7-py/docs/language/operators.md) | `uv run a7 run examples/030_calculator.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/030_calculator.out) |
| [031_number_guessing.a7](https://github.com/code5717/a7-py/blob/master/examples/031_number_guessing.a7) | [control flow](/a7-py/docs/language/control-flow.md) | `uv run a7 run examples/031_number_guessing.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/031_number_guessing.out) |
| [032_prime_numbers.a7](https://github.com/code5717/a7-py/blob/master/examples/032_prime_numbers.a7) | [control flow](/a7-py/docs/language/control-flow.md) | `uv run a7 run examples/032_prime_numbers.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/032_prime_numbers.out) |
| [033_fibonacci.a7](https://github.com/code5717/a7-py/blob/master/examples/033_fibonacci.a7) | [control flow](/a7-py/docs/language/control-flow.md) | `uv run a7 run examples/033_fibonacci.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/033_fibonacci.out) |
| [034_string_utils.a7](https://github.com/code5717/a7-py/blob/master/examples/034_string_utils.a7) | [arrays strings](/a7-py/docs/language/arrays-strings.md) | `uv run a7 run examples/034_string_utils.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/034_string_utils.out) |
| [035_matrix.a7](https://github.com/code5717/a7-py/blob/master/examples/035_matrix.a7) | [arrays strings](/a7-py/docs/language/arrays-strings.md) | `uv run a7 run examples/035_matrix.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/035_matrix.out) |
| [036_control_flow_edges.a7](https://github.com/code5717/a7-py/blob/master/examples/036_control_flow_edges.a7) | [control flow](/a7-py/docs/language/control-flow.md) | `uv run a7 run examples/036_control_flow_edges.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/036_control_flow_edges.out) |
| [037_language_tour.a7](https://github.com/code5717/a7-py/blob/master/examples/037_language_tour.a7) | [declarations](/a7-py/docs/language/declarations.md) | `uv run a7 run examples/037_language_tour.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/037_language_tour.out) |
| [038_inventory_report.a7](https://github.com/code5717/a7-py/blob/master/examples/038_inventory_report.a7) | [aggregate types](/a7-py/docs/language/aggregate-types.md) | `uv run a7 run examples/038_inventory_report.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/038_inventory_report.out) |
| [039_text_analyzer.a7](https://github.com/code5717/a7-py/blob/master/examples/039_text_analyzer.a7) | [arrays strings](/a7-py/docs/language/arrays-strings.md) | `uv run a7 run examples/039_text_analyzer.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/039_text_analyzer.out) |
| [040_task_board.a7](https://github.com/code5717/a7-py/blob/master/examples/040_task_board.a7) | [aggregate types](/a7-py/docs/language/aggregate-types.md) | `uv run a7 run examples/040_task_board.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/040_task_board.out) |
| [041_route_simulation.a7](https://github.com/code5717/a7-py/blob/master/examples/041_route_simulation.a7) | [control flow](/a7-py/docs/language/control-flow.md) | `uv run a7 run examples/041_route_simulation.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/041_route_simulation.out) |
| [042_gradebook.a7](https://github.com/code5717/a7-py/blob/master/examples/042_gradebook.a7) | [arrays strings](/a7-py/docs/language/arrays-strings.md) | `uv run a7 run examples/042_gradebook.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/042_gradebook.out) |
| [043_math_library.a7](https://github.com/code5717/a7-py/blob/master/examples/043_math_library.a7) | [stdlib](/a7-py/docs/stdlib.md) | `uv run a7 run examples/043_math_library.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/043_math_library.out) |
| [044_indexing_rules.a7](https://github.com/code5717/a7-py/blob/master/examples/044_indexing_rules.a7) | [arrays strings](/a7-py/docs/language/arrays-strings.md) | `uv run a7 run examples/044_indexing_rules.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/044_indexing_rules.out) |
| [045_formatting.a7](https://github.com/code5717/a7-py/blob/master/examples/045_formatting.a7) | [stdlib](/a7-py/docs/stdlib.md) | `uv run a7 run examples/045_formatting.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/045_formatting.out) |
| [046_match_full.a7](https://github.com/code5717/a7-py/blob/master/examples/046_match_full.a7) | [control flow](/a7-py/docs/language/control-flow.md) | `uv run a7 run examples/046_match_full.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/046_match_full.out) |
| [047_safety_obligations.a7](https://github.com/code5717/a7-py/blob/master/examples/047_safety_obligations.a7) | [safety](/a7-py/docs/language/memory.md) | `uv run a7 run examples/047_safety_obligations.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/047_safety_obligations.out) |
| [048_worklist_traversal.a7](https://github.com/code5717/a7-py/blob/master/examples/048_worklist_traversal.a7) | [control flow](/a7-py/docs/language/control-flow.md) | `uv run a7 run examples/048_worklist_traversal.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/048_worklist_traversal.out) |
| [049_expense_ledger.a7](https://github.com/code5717/a7-py/blob/master/examples/049_expense_ledger.a7) | [aggregate types](/a7-py/docs/language/aggregate-types.md) | `uv run a7 run examples/049_expense_ledger.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/049_expense_ledger.out) |
| [050_tip_split.a7](https://github.com/code5717/a7-py/blob/master/examples/050_tip_split.a7) | [control flow](/a7-py/docs/language/control-flow.md) | `uv run a7 run examples/050_tip_split.a7` | [fixture](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/050_tip_split.out) |

## Programs that are rejected on purpose

Every program above must compile, build, run, and match its fixture. Negative
examples live under `examples/rejected/`, paired with required diagnostics in
`examples/rejected/manifest.json` and checked by `test/test_rejected_examples.py`.
They test direct and mutual source recursion, a divisor mutated through a `ref`
parameter, `new [N]T`, an `i32` subscript, and an unknown standard-library call.

```bash
uv run pytest test/test_rejected_examples.py
```

## Choose a learning path

Start with `001_hello` for toolchain setup, `037_language_tour` for an overview,
and `014_generics` for generic calls, `where T: Integer` constraints, and
generic structs. `025_linked_list` and `026_binary_tree` implement traversal
with loops because source recursion is banned. `016_unions` shows tagged-union
payload bindings, `018_modules` imports `modules/geometry.a7`, and
`036_control_flow_edges` demonstrates labeled `break` and `continue`. Programs
from `038_inventory_report` through `050_tip_split` combine structs, enums,
slices, formatting, and control flow in small applications.

## Verify the suite

```bash
uv run python scripts/verify_examples_e2e.py
```

Write a machine-readable report with:

```bash
uv run python scripts/verify_examples_e2e.py --json-report /tmp/a7-examples.json
```

Inspect `ok`, `passed`, `total`, and each per-example entry rather than treating
report creation as a pass. Debug, release, and fast native builds are listed on
[Release](/a7-py/docs/release.md). Query current repository counts with
`uv run python scripts/project_status.py`.
