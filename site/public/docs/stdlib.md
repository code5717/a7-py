---
title: Standard library
nav: Standard library
group: Reference
summary: Every registered std/io and std/math call, its arguments, and current restrictions.
order: 30
---

# Standard library

A7 exposes standard library modules through a typed compiler registry.
`std/io` and `std/math` are the two registered modules (their short spellings
`io` and `math` are also accepted). Literal `std/` paths are reserved for
shipped modules; missing reserved modules such as `std/ascii` fail with exit
code 3.

`Option(T)` and `Result(T, E)` are canonical tagged unions in the prelude of
every file. `Option` defines `some: T` and `none: bool`; `Result` defines
`ok: T` and `err: E`. User declarations with those names fail with exit 6. The
prelude does not import modules or provide `std/option` or `std/result` helper
functions.

## Registered printing effects

`io.print`, `io.println`, and `io.eprintln` return `void` and are valid only as
statements (including inside `defer` and `for` headers). Passing them to a
binding, an `if` or `match` result, or a format argument fails with semantic
exit 6. Existing type and exact-constant errors are reported first. `io.println_ok`
returns `Result(usize, io.IoErr)` and can be saved or matched.

## Implemented modules

### std/io

```a7
io :: import "std/io"

main :: fn() {
    io.print("Hello, ")
    io.println("{}!", "A7")
    io.eprintln("diagnostic {}", 42)
}
```

`print` and `println` write `Hello, A7!` and a newline to stdout. `eprintln`
writes `diagnostic 42` and a newline to stderr.

These are built-in call forms, not user-definable variadic A7 functions:

| Call | Result | Behavior | Status |
| --- | --- | --- | --- |
| `io.print()` | `void` | Write an empty string to stdout | supported |
| `io.print(format: string, values...)` | `void` | Write formatted text to stdout without a trailing newline | limited |
| `io.println()` | `void` | Write a newline to stdout | supported |
| `io.println(format: string, values...)` | `void` | Write formatted text and a newline to stdout | limited |
| `io.eprintln()` | `void` | Write a newline to stderr | supported |
| `io.eprintln(format: string, values...)` | `void` | Write formatted text and a newline to stderr | limited |

The format argument must be a string literal. Each `{}` placeholder consumes
one trailing argument, and counts must match. `{{` prints `{` and `}}` prints
`}` without consuming an argument; other brace text such as `{ }` prints
literally. Formatting arbitrary aggregate values is unverified, so stick to
numbers, strings, booleans, and characters.

### Recoverable I/O

| Call | Result | Input rule |
| --- | --- | --- |
| `io.println_ok(format, values...)` | `Result(usize, io.IoErr)` | Same literal-format rule as `println`; empty printing is supported |
| `io.read_line(buf)` | `Result(usize, io.IoErr)` | One mutable `[]u8` slice (for example a slice of a stack array) |

```a7
io :: import "std/io"
main :: fn() {
    buf: [32]u8
    result := io.read_line(buf[0..])
    match result {
        case .ok(n): { io.println("read {} bytes", n) }
        case .err(e): { io.println("read error {}", e) }
    }
}
```

`println_ok` counts written bytes including the newline. `read_line` stores and
counts the newline and leaves remaining bytes for later reads. A full buffer
returns its byte count so the next call continues the line. EOF after bytes
returns the partial count; EOF before any bytes returns `io.IoErr.EndOfStream`.
An empty buffer returns `ok(0)` without reading. Other error variants are
`WriteFailed`, `FlushFailed`, and `ReadFailed`.

Files that name `io.IoErr` must import `io`. Errors require explicit `match`
handling; there is no error-propagation operator.

### std/math

```a7
io :: import "std/io"
math :: import "std/math"

main :: fn() {
    value: f64 = 9.0
    io.println("sqrt = {}", math.sqrt(value))
}
```

In the table below, `F` stands for `f32` or `f64`, and `N` stands for a
compatible numeric type. Transcendental functions require floating-point
arguments.

| Call | Semantic result type | Operation | Status |
| --- | --- | --- | --- |
| `math.sqrt(x: F)` | `F` | Square root | supported for checked floating inputs |
| `math.abs(x: N)` | `N` | Absolute value | limited for signed integers |
| `math.floor(x: F)` | `F` | Round down to an integral float | supported |
| `math.ceil(x: F)` | `F` | Round up to an integral float | supported |
| `math.sin(x: F)` | `F` | Sine in radians | supported |
| `math.cos(x: F)` | `F` | Cosine in radians | supported |
| `math.tan(x: F)` | `F` | Tangent in radians | supported |
| `math.log(x: F)` | `F` | Natural logarithm | supported for checked positive inputs |
| `math.exp(x: F)` | `F` | Base-e exponential | supported |
| `math.min(a: N, b: N)` | Compatible numeric type | Smaller argument | limited to compatible numeric arguments |
| `math.max(a: N, b: N)` | Compatible numeric type | Larger argument | limited to compatible numeric arguments |

Unary calls take one argument; `min` and `max` take two arguments where one
type is assignable to the other (prefer matching explicit types). Math calls
lower to Zig builtins. Signed `abs` converts the result back to the input type,
and the minimum signed integer wraps to itself in every build profile. Domain
errors, non-finite floats, and integer edge values are not checked guarantees.

Call standard-library operations directly; assigning `math.sqrt` or another
registered operation to a function variable is rejected. Typed spellings such as
`sqrt_f32` and `sqrt_f64` from specification planning notes are not registered.

## Not registered yet

| API | Status | Qualification |
| --- | --- | --- |
| `std/mem`, `std/string` | unavailable | Stub files in the repo are not registered. |
| `std/random`, `std/debug` | planned | No registry entries exist. |
| Growable collections | planned | No collection modules or automatic memory lowering exist. |
| File and network I/O | unavailable | No current standard-library API exists. |
| Concurrency primitives | planned | Waiting on language and compiler prerequisites. |

See [Status](/a7-py/docs/status.md) and [Builtins](/a7-py/docs/language/builtins.md).
Evidence: [registry](https://github.com/code5717/a7-py/blob/master/a7/stdlib/__init__.py),
[io entries](https://github.com/code5717/a7-py/blob/master/a7/stdlib/io.py),
[math entries](https://github.com/code5717/a7-py/blob/master/a7/stdlib/math.py),
[call validation](https://github.com/code5717/a7-py/blob/master/a7/passes/type_checker.py),
and [Zig lowering](https://github.com/code5717/a7-py/blob/master/a7/backends/zig.py).
