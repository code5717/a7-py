---
title: Structs, enums, and unions
nav: Aggregate types
group: Reference
summary: Structs, enums, unions, initialization, and payload restrictions.
order: 17
---

# Structs, enums, and unions

Aggregate declarations use `Name :: struct`, `Name :: enum`, or `Name :: union`. Structs group fields, enums name integer variants, and unions hold one active payload at a time.

## Structs and initialization

Struct literals must initialize every field once, either all by name or in declaration order. Missing, unknown, or duplicate fields are rejected. A struct variable declared without an initializer is zero-initialized.

```a7
Counter :: struct {
    value: i32
}
counter := Counter{value: 0}
counter.value = 1
```

Structs copy by value; copying a struct does not deep-copy any `ref` fields inside it. Access fields with `value.field` on values or nil-checked references.

## Enums

```a7
Color :: enum {
    Red,
    Green,
    Blue
}
```

Plain enum variants default to integer tags starting at 0; set explicit values with `Name = integer`. Access variants through the enum type (`Color.Red`) and match them with `case` patterns. Plain enums do not carry payloads; use `union(tag)` or prelude `Option(T)`/`Result(T, E)` for tagged data.

Enums with explicit values pick the smallest fitting tag type from `i32`, `u32`, `i64`, and `u64`, including incremented successors (`Big :: enum { A = 4294967295, B }` uses `i64` because `B` is 4294967296). If no supported tag type fits all variants, codegen rejects the enum. See [wide-enum tests](https://github.com/code5717/a7-py/blob/master/test/test_enum_tag_types.py).

## Unions

Untagged unions store one field without an automatic runtime tag:

```a7
Value :: union {
    int_val: i32
    float_val: f64
}
int_value := Value{int_val: 42}
```

An untagged `union` literal initializes one existing field matching its declared type. Reading union fields type-checks against the field's declared type, though the compiler does not track which untagged field is active at runtime.

Tagged unions (`union(tag)`) track the active variant and match with leading-dot arms:

```a7
Payload :: union(tag) {
    number: i32
    flag: bool
}

p := Payload{number: -17}
match p {
    case .number(n): io.println("{}", n)
    case .flag(b): io.println("{}", b)
}
```

By-value payload bindings (`case .tag(name):`) work for payloads without `string`, including generic tagged unions such as `Option($T)` once instantiated. Variants containing `string` (directly or inside a field) require tag-only arms (`case .err:`). Matching a `ref` tagged union requires proving the reference is non-nil before `match`.

## Status and restrictions

Status: supported for value structs and plain enums; limited for unions. `union(tag)` supports leading-dot `match` arms with non-`string` payload capture and enforces non-nil proofs when matching `ref` tagged unions, while full lifetime and payload-safety guarantees remain incomplete. Multiple return values and destructuring are cut; return a named struct instead.

`pub` on a struct field is accepted without restricting field visibility. Generic aggregates are covered in [generics](generics.md).

## Evidence

- [examples/009_struct.a7](https://github.com/code5717/a7-py/blob/master/examples/009_struct.a7)
- [examples/010_enum.a7](https://github.com/code5717/a7-py/blob/master/examples/010_enum.a7)
- [examples/016_unions.a7](https://github.com/code5717/a7-py/blob/master/examples/016_unions.a7)
- [examples/023_inline_structs.a7](https://github.com/code5717/a7-py/blob/master/examples/023_inline_structs.a7)
- [docs/STATUS.md](https://github.com/code5717/a7-py/blob/master/docs/STATUS.md)

## Related topics

[Language overview](../language.md) · [Current status](../status.md) · [Examples](../examples.md)
