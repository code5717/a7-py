---
title: Declarations and scope
nav: Declarations
group: Reference
summary: Mutable variables, constants, initialization, aliases, and scope.
order: 11
---

# Declarations and scope

Use `::` for constants, `:=` for type-inferred mutable variables, and `name: Type = value` for explicitly typed mutable variables. A typed declaration without an initializer is also a mutable variable.

```a7
limit :: 10
count := 0
index: usize = 0
buffer: [4]u8
count = count + 1
```

Untyped numeric constants keep exact precision and fit their destination type at each use. Constant arithmetic, binding depth, and retained exact values are bounded by compiler limits (see [specification limits](https://github.com/code5717/a7-py/blob/master/docs/SPEC.md#appendix-c-implementation-limits)).

## Initialization and assignment

Constants (`::`) cannot be reassigned. Variables accept `=` and the compound assignments in [operators](operators.md). Although older specification comments call `x: i32 = 42` immutable, the compiler creates a mutable variable for any `: Type = value` declaration. Use `::` when you need immutability.

Fixed arrays without an initializer are zero-initialized. Initialized arrays require a literal matching the declared length. Scalar-fill syntax (`[3]i32 = 7`) is rejected; use an element literal or a loop instead.

## Scope and shadowing

Blocks create nested scopes. Lookup searches the current scope, enclosing scopes, file scope, imports, and then builtins.

Inner scopes can shadow outer names, though redeclaring a name in the same scope is an error. Shadowing a module import alias in an inner block hides that module within that block. A local binding cannot share the same name as an import alias in its own file (see [modules](modules.md)).

Function value parameters are immutable; copy a parameter with `:=` to modify a local value. Use `ref` parameters to modify caller storage (see [memory](memory.md)).

## Aliases and visibility

```a7
Handle :: u64
Vector :: [3]f32
```

Type aliases name an existing type without creating a distinct runtime type.

`pub` marks a top-level function, binding, or type for export, though cross-file visibility is controlled by name prefixes: top-level `_name` is private to its file, and other top-level names are public (see [modules](modules.md)). Local bindings and parameters cannot use `pub`.

## Status and restrictions

Status: supported for single bindings and local shadowing. Multiple declarations, tuple returns, and destructuring are cut (parse exit 5). `var` and `const` are not declaration keywords; use `::`, `:=`, or `:`.

## Evidence

- [a7/parser.py](https://github.com/code5717/a7-py/blob/master/a7/parser.py)
- [a7/passes/semantic_validator.py](https://github.com/code5717/a7-py/blob/master/a7/passes/semantic_validator.py)
- [test/test_semantic_analysis.py](https://github.com/code5717/a7-py/blob/master/test/test_semantic_analysis.py)
- [test/test_module_alias_shadowing.py](https://github.com/code5717/a7-py/blob/master/test/test_module_alias_shadowing.py)
- [examples/002_var.a7](https://github.com/code5717/a7-py/blob/master/examples/002_var.a7)

## Related topics

[Language overview](../language.md) · [Current status](../status.md) · [Examples](../examples.md)
