---
title: Builtins and keyword index
nav: Builtins
group: Reference
summary: Current intrinsics, reserved operations, and the complete keyword index.
order: 21
---

# Builtins and keyword index

`@type_set(...)` defines a compile-time type set for [generic constraints](generics.md), and `cast(Type, value)` performs a checked numeric or `char <-> u8` conversion. Other `@name` intrinsics in the specification are not implemented.

## Supported and reserved operations

| Spelling | Status | Notes |
| --- | --- | --- |
| `@type_set(...)` | Limited | Works inline (`$T: @type_set(i32, i64)`) and as a file-scope alias |
| `cast(Type, value)` | Limited | Numeric, `char <-> u8`, and `0..=255` byte-to-`char` conversions requiring range proofs |
| `@size_of`, `@align_of` | Unavailable | Reserved or parsed; not semantically resolved or lowered |
| `@type_id`, `@type_name` | Unavailable | No runtime reflection interface |
| `@unreachable` | Unavailable | Reserved intrinsic spelling |
| `@likely`, `@unlikely` | Unavailable | No branch-hint lowering |
| `tensor_*` | Planned | Design sketches in the array proposal, not runtime operations |

See [standard library](../stdlib.md) for registered `std/io` and `std/math` functions. Planned assertion, allocation, ASCII, string, and typed math helpers in the specification are not callable.

## Keyword index

These groups cover every entry in `Tokenizer.KEYWORDS`. Lexical reservation does not mean every syntactic form is runnable.

| Words | Reference and disposition |
| --- | --- |
| `and`, `or`, `not` | [Operators](operators.md), boolean logic (`not` is reserved; `!` is used in examples) |
| `as` | Reserved; use `cast(Type, value)` instead |
| `bool`, `char`, `string`, `f32`, `f64` | [Types](types.md), primitive types |
| `i8`, `i16`, `i32`, `i64`, `isize` | [Types](types.md), signed integer types |
| `u8`, `u16`, `u32`, `u64`, `usize` | [Types](types.md), unsigned integer types |
| `int`, `uint` | Reserved; unavailable as public integer types |
| `float`, `let` | Reserved keywords; use `f32`/`f64` for floats and `:=`/`:` for variables |
| `true`, `false`, `nil` | [Syntax](syntax.md), boolean and reference literals |
| `if`, `else`, `for`, `while`, `in` | [Control flow](control-flow.md), branches and loops |
| `match`, `case`, `fall` | [Control flow](control-flow.md), pattern matching and explicit fallthrough |
| `break`, `continue`, `ret` | [Control flow](control-flow.md), jumps and returns |
| `fn` | [Functions](functions.md), function declarations and types |
| `struct`, `enum`, `union` | [Aggregates](aggregate-types.md), aggregate declarations |
| `new`, `del`, `defer`, `ref` | [Memory](memory.md), heap allocation, cleanup, and references |
| `import`, `pub` | [Modules](modules.md), module imports and exports |
| `where` | [Generics](generics.md), constraint conjunctions (`where T: Numeric, U: Float`) |

## Specification words that are not lexer keywords

`cast`, `const`, `self`, `size_of`, `type`, `using`, and `var` appear in the specification's keyword list without being reserved in `Tokenizer.KEYWORDS`. `cast` has dedicated parser support, `self` works as an ordinary identifier, and the remaining words are not runnable declaration or type keywords. `number` is rejected as a public type alias.

## Internal grammar and diagnostics

The specification's token table, AST descriptions, and grammar summary document compiler internals, not a separate list of runnable features. See [compiler](../compiler.md) for actual CLI modes, exit codes, and diagnostics.

## Status and restrictions

Status: limited. Reserved keywords and AST nodes do not guarantee runnable support; check each topic page and [current status](../status.md) for verified behavior.

## Evidence

- [a7/tokens.py](https://github.com/code5717/a7-py/blob/master/a7/tokens.py)
- [a7/parser.py](https://github.com/code5717/a7-py/blob/master/a7/parser.py)
- [docs/SPEC.md](https://github.com/code5717/a7-py/blob/master/docs/SPEC.md)
- [docs/STATUS.md](https://github.com/code5717/a7-py/blob/master/docs/STATUS.md)

## Related topics

[Language overview](../language.md) · [Current status](../status.md) · [Examples](../examples.md)
