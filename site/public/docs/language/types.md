---
title: Types and conversions
nav: Types
group: Reference
summary: Numeric types, inference, casts, compatibility, and nil.
order: 12
---

# Types and conversions

Choose explicit-width integers for data. Use `usize` for lengths, capacities, allocation sizes, array indices, and slice bounds. Reserve `isize` for signed pointer-sized offsets and position differences.

## Primitive types

| Type | Width | Values or purpose |
| --- | --- | --- |
| `bool` | Logical | `true` or `false` |
| `i8` | 8 bits | -128 to 127 |
| `i16` | 16 bits | -32768 to 32767 |
| `i32` | 32 bits | -2^31 to 2^31 - 1 |
| `i64` | 64 bits | -2^63 to 2^63 - 1 |
| `u8` | 8 bits | 0 to 255 |
| `u16` | 16 bits | 0 to 65535 |
| `u32` | 32 bits | 0 to 2^32 - 1 |
| `u64` | 64 bits | 0 to 2^64 - 1 |
| `usize` | Target pointer width | Non-negative sizes and indices |
| `isize` | Target pointer width | Signed offsets |
| `f32` | 32 bits | IEEE 754 single precision |
| `f64` | 64 bits | IEEE 754 double precision |
| `char` | 8 bits | Byte character, 0 through 255 |
| `string` | Composite | Character data and length |

`int`, `uint`, and `number` are not valid public integer types. The lexer reserves `float`, but use `f32` or `f64` in A7 code.

## Inference and compatibility

`name := expression` infers a variable's type from its initializer. Explicit `: Type` declarations check the initializer against that type.

Integer literals adopt the destination integer type when their value fits, including in function arguments and return values. Typed numeric values do not widen or narrow implicitly; use `cast(Type, value)` when converting between numeric types.

Arrays (`[N]T`) and slices (`[]T`) are distinct types. A fixed array does not convert to a slice parameter implicitly; pass a slice view (`arr[..]`) instead. Ordinary lvalues pass directly to `ref T` parameters.

## Casts

```a7
converted := cast(f64, 42)
```

`cast(Type, value)` converts primitive numeric types when the safety pass proves the value fits the destination range. It also supports `cast(u8, ch)`, `cast(char, byte_u8)`, and `0..=255` range-proven integer-to-`char` casts. Narrowing or unproved conversions are rejected at compile time.

## Composite and nullable types

Arrays use `[N]T`, nested arrays use `[N][M]T`, slices use `[]T`, and references use `ref T`. Structs, enums, unions, function types, and generics have their own reference pages.

`nil` applies only to reference types (`ref T`), never to scalars, arrays, or value structs. A `new T` allocation returns a nullable reference that requires a `nil` check before field access. Separating non-null and optional references is planned, not current syntax.

## Status and restrictions

Status: limited. Core scalar types and value aggregates work; dynamic shift safety, signed numeric edge cases, full union safety, and some generic compatibility paths remain incomplete.

## Evidence

- [a7/types.py](https://github.com/code5717/a7-py/blob/master/a7/types.py)
- [a7/cast_classifier.py](https://github.com/code5717/a7-py/blob/master/a7/cast_classifier.py)
- [test/test_cast_safety_matrix.py](https://github.com/code5717/a7-py/blob/master/test/test_cast_safety_matrix.py)
- [docs/SAFETY_CONTRACT.md](https://github.com/code5717/a7-py/blob/master/docs/SAFETY_CONTRACT.md)
- [docs/STATUS.md](https://github.com/code5717/a7-py/blob/master/docs/STATUS.md)

## Related topics

[Language overview](../language.md) · [Current status](../status.md) · [Examples](../examples.md)
