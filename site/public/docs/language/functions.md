---
title: Functions and callbacks
nav: Functions
group: Reference
summary: Declarations, parameters, returns, callbacks, and recursion restrictions.
order: 15
---

# Functions and callbacks

Declare a function with `name :: fn(parameters) ReturnType { ... }`. Omit the return type for void functions. `ret expression` returns a value; `ret` exits a void function.

```a7
add :: fn(x: i32, y: i32) i32 {
    ret x + y
}
```

## Parameters and returned values

Value parameters are immutable. Copy a parameter into a `:=` variable to modify it locally. A `ref T` parameter aliases caller storage; pass an ordinary lvalue with no address-of syntax.

A function returns at most one value. Return a named struct when several results belong together. Multiple return values and destructuring are cut (parse exit 5).

## Nested functions

Functions can declare nested functions that use their own parameters and locals. Capture-free nested functions can be called or returned as values, and separate enclosing functions can each declare the same helper name.

```a7
outer :: fn(k: i32) i32 {
    helper :: fn(v: i32) i32 { ret v + 1 }
    ret helper(k)
}
```

Reading an enclosing function's local or parameter fails at codegen (exit 7). Pass outer values as explicit arguments instead. See [nested function tests](https://github.com/code5717/a7-py/blob/master/test/test_nested_function_codegen.py).

## Function types and callbacks

A function type is written `fn(i32, i32) i32`. You can bind a function to a variable, alias a callback type, and pass callbacks as arguments:

```a7
io :: import "std/io"

BinaryOp :: fn(i32, i32) i32

add :: fn(a: i32, b: i32) i32 {
    ret a + b
}

apply :: fn(op: BinaryOp, a: i32, b: i32) i32 {
    ret op(a, b)
}

main :: fn() {
    raw: fn(i32, i32) i32 = add
    callback: BinaryOp = add
    io.println("{} {}", raw(8, 3), apply(callback, 8, 3))
}
// prints "11 11"
```

Inferred bindings (`f := add`) retain their checked function type. Mutable function bindings can be reassigned or passed to `ref fn(...)` parameters; copying `saved := f` keeps the earlier target if `f` changes later. Generic function aliases remain compile-time aliases rather than runtime polymorphic values. `ref fn(...)` represents a nullable function reference, distinct from a plain `fn(...)` value.

## Receiver-style functions

A function can take a struct or `ref` struct as its first parameter and is called explicitly as `increment(counter)`. Method-call sugar (`counter.increment()`) is planned, not current syntax.

```a7
Counter :: struct {
    value: i32
}

increment :: fn(counter: ref Counter) {
    counter.value += 1
}
```

## Recursion and variadics

Recursion is banned. The compiler rejects direct recursion, mutual call cycles, and known cycles through aliases or callbacks. Use loops, explicit stacks, or index-based worklists instead (see `025_linked_list.a7` and `026_binary_tree.a7`).

User variadic parameters (`values: ..i32`) are cut. They parse only so the compiler can reject them at semantic exit 6 and tell callers to pass a slice (`[]i32`). Only registered `std/io` formatting functions such as `io.println` accept variable arguments.

## Status and restrictions

Status: supported for ordinary functions and capture-free callbacks. Generic specialization and method-call sugar have separate limits. User variadics, multi-return, and destructuring are cut. See [generics](generics.md) and [memory](memory.md).

## Evidence

- [examples/004_func.a7](https://github.com/code5717/a7-py/blob/master/examples/004_func.a7)
- [examples/017_methods.a7](https://github.com/code5717/a7-py/blob/master/examples/017_methods.a7)
- [examples/022_function_pointers.a7](https://github.com/code5717/a7-py/blob/master/examples/022_function_pointers.a7)
- [examples/027_callbacks.a7](https://github.com/code5717/a7-py/blob/master/examples/027_callbacks.a7)
- [docs/STATUS.md](https://github.com/code5717/a7-py/blob/master/docs/STATUS.md)

## Related topics

[Language overview](../language.md) · [Current status](../status.md) · [Examples](../examples.md)
