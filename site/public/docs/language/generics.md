---
title: Generics and type sets
nav: Generics
group: Reference
summary: Type parameters, concrete specialization, type sets, and current limits.
order: 18
---

# Generics and type sets

Generic type parameters start with `$`, such as `$T`. Functions can declare type parameters in a parameter list (`identity($T) :: fn(x: $T) $T`) or inline (`identity :: fn(x: $T) $T`). Concrete call arguments infer type parameters when possible.

```a7
identity($T) :: fn(value: $T) $T {
    ret value
}
```

Calling `identity(7)` or `identity("ok")` monomorphizes a concrete version for each type.

Each concrete instantiation checks literal bounds, fixed-array element literals (`values: [2]$T = [1, 2]`), generic `cast($T, float)` range safety, and numeric `match` patterns against the substituted type (for example, `i8` accepts `1` and rejects `300`). Escaping uncalled, global, or imported generic callable origins are rejected; bound generic function aliases keep their instantiated signature, while mutable, captured, or aggregate generic callbacks still have checking gaps and runtime generic dispatch is not implemented.

`$N` value parameters accept declared scalar types and instantiate from literals (`Buf(4)`), named constants (`Buf(SIZE)`), or unique call-argument inference.

## Generic structs

```a7
Box :: struct {
    value: $T
}
Pair($A, $B) :: struct {
    first: $A
    second: $B
}
```

Instantiate generic structs with concrete type arguments, such as `Box(i32){value: 7}` or `Pair(i32, string){first: 7, second: "ok"}`. Generic structs do not provide a standard collection library.

## Type sets and constraints

`@type_set(i8, i16, i32)` restricts which types a generic parameter accepts. The compiler provides predefined type sets: `Numeric`, `Integer`, `Float`, `Signed`, and `Unsigned`.

File-scope aliases (`IntOnly :: @type_set(i32, i64)`) and inline constraints (`$T: @type_set(i32, i64)`) both work at compile time and emit no Zig code. Conjunctions using `where` (such as `where T: Numeric, U: Float`) work before `{` on functions and after `{ ... }` on structs and unions; richer predicates are unsupported.

A constrained type parameter can be passed to another generic when its constraint is a nonempty subset of the target constraint (for example, `Float` satisfies `Numeric`, while `Numeric` does not satisfy `Float`). Record constraints resolve in their defining file, keeping their own module scope when imported.

This complete program prints `42`:

```a7
io :: import "std/io"

identity($T: Numeric) :: fn(value: $T) $T {
    ret value
}

main :: fn() {
    io.println("{}", identity(42))
}
```

## Status and restrictions

Status: limited. Direct generic functions, generic structs, `$N` value parameters, and basic type-set constraints work. Deeper call-chain inference and unresolved destinations such as `[2]$T` remain incomplete.

Generic structs and unions enforce generic argument arity at declaration and use sites, reject mismatched arithmetic across distinct type parameters (such as `$T + $U` or `$T + i32`), and reject negating unsigned generic constraints. Generic tagged unions specialize positionally and reject by-value `match` payload bindings whose instantiated payload holds `string`, while prelude `Option(T)` and `Result(T, E)` are available without imports. Generic enums are unsupported.

Generic parameter names must start with a letter after `$` (for example `$T1` is valid; `$123` is not). Prefer consistent `$T` spellings across headers and bodies.

## Evidence

- [examples/014_generics.a7](https://github.com/code5717/a7-py/blob/master/examples/014_generics.a7)
- [a7/generics.py](https://github.com/code5717/a7-py/blob/master/a7/generics.py)
- [test/test_semantic_generics.py](https://github.com/code5717/a7-py/blob/master/test/test_semantic_generics.py)
- [a7/tokens.py](https://github.com/code5717/a7-py/blob/master/a7/tokens.py)
- [docs/STATUS.md](https://github.com/code5717/a7-py/blob/master/docs/STATUS.md)

## Related topics

[Language overview](../language.md) · [Current status](../status.md) · [Examples](../examples.md)
