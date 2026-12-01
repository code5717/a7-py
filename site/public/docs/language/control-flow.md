---
title: Control flow
nav: Control flow
group: Reference
summary: Conditions, loops, match patterns, labels, and restricted fallthrough.
order: 14
---

# Control flow

A7 provides `if` and `match` (as statements and expressions), plus `while` and `for` loops. Conditions must be `bool` expressions, and branch bodies use braces.

## Conditions

```a7
if value < 0 {
    io.println("negative")
} else if value > 0 {
    io.println("positive")
} else {
    io.println("zero")
}
```

An `if` expression returns a value from its branches: `abs := if x >= 0 { x } else { -x }`.

## Loops and iteration

Use `while condition { ... }` for condition-controlled loops, `for { ... }` for infinite loops, and `for init; condition; update { ... }` for C-style loops.

Iterate arrays and slices with `for value in items`, or `for index, value in items` to bind a `usize` index.

```a7
numbers: [3]i32 = [10, 20, 30]
sum := 0
for index, value in numbers {
    sum += value
}
```

C-style `for` loops keep initialization, condition, and update in one header:

```a7
total := 0
for i := 1; i <= 5; i += 1 {
    if i % 2 == 0 {
        continue
    }
    total += i
}
// total is 9
```

The `for index, value` loop index has type `usize`. Using it to index an array or slice still requires a bounds proof.

## Labels and jumps

`ret` exits a function. `break` exits the innermost loop, and `continue` starts its next iteration. Attach a label with `@outer` right before `for` or `while`, then target it with `break outer` or `continue outer`. The older `outer: for` syntax is rejected.

```a7
numbers: [5]i32 = [3, 5, 7, 9, 11]
break_total := 0
@outer_break for value in numbers {
    if value == 7 {
        break outer_break
    }
    break_total += value
}
// break_total is 8; continue outer_break yields 28
```

Statements after `ret`, `break`, `continue`, or an always-terminating branch are unreachable and rejected.

## Matching

`match value { case pattern: body ... else: body }` supports literal, enum, range, wildcard (`_`), and identifier patterns.

- Separate multiple patterns in one arm with commas (`case 1, 2, 3:`).
- Write inclusive ranges with `..` (`case 4..10:`); range subjects must be numeric or `char`.
- An identifier pattern matches an existing constant in scope (an unknown name fails at semantic exit 6). Use `_` for a wildcard and read the matched value inside the arm.
- Tagged unions (`union(tag)`) bind non-`string` payloads with `case .tag(name):`; variants holding `string` require tag-only `case .tag:` arms.
- Overlap checks validate integer and range patterns at exact precision and re-check generic patterns for each concrete instantiation.

```a7
value := 5
match value {
    case 0: io.println("zero")
    case 1, 2, 3: io.println("small")
    case 4..10: io.println("range")
    else: io.println("other")
}
// prints "range"
```

A `match` expression returns a value from its arms:

```a7
score :: fn(x: i32) i32 {
    ret match x {
        case _: x + 1
    }
}
// score(4) returns 5
```

Cases do not fall through automatically. Use `fall` as the final statement of a non-final statement `case` to continue into the next arm. `fall` is disallowed in `match` expressions and inside nested blocks.

```a7
io :: import "std/io"

main :: fn() {
    value := 1
    match value {
        case 1: {
            io.println("one")
            fall
        }
        case 2: {
            io.println("two")
        }
        else: {
            io.println("other")
        }
    }
}
// prints "one", then "two"
```

## Unmatched statement cases

A statement `match` may omit `else` and do nothing when no pattern matches. A `match` expression must handle every path (typically with `else`) so it always yields a value.

## Status and restrictions

Status: supported for the example-backed loop and match forms; limited for safety proofs across arbitrary control flow. Recursion is banned in A7 source; rewrite recursive algorithms using loops and an explicit stack or worklist.

## Evidence

- [examples/021_control_flow.a7](https://github.com/code5717/a7-py/blob/master/examples/021_control_flow.a7)
- [examples/036_control_flow_edges.a7](https://github.com/code5717/a7-py/blob/master/examples/036_control_flow_edges.a7)
- [a7/passes/semantic_validator.py](https://github.com/code5717/a7-py/blob/master/a7/passes/semantic_validator.py)
- [docs/SPEC.md](https://github.com/code5717/a7-py/blob/master/docs/SPEC.md)

## Related topics

[Language overview](../language.md) · [Current status](../status.md) · [Examples](../examples.md)
