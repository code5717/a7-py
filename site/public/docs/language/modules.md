---
title: Modules and visibility
nav: Modules
group: Reference
summary: File imports, aliases, visibility, and combined Zig output.
order: 20
---

# Modules and visibility

Each `.a7` file is a module. The frontend resolves imports and lowers all loaded modules into a single Zig output file rather than linking separate object files or packages.

## Imports and aliases

```a7
io :: import "std/io"
math :: import "std/math"
console :: import "std/io"
```

Import aliases are local to the declaring file: `console.println(...)` calls the same built-in `std/io` module as `io.println(...)`. Selected imports (`import "helper" { answer }`) bind specific public names from a file or stdlib module. `using import` is rejected at semantic exit 6.

`Option(T)` and `Result(T, E)` are in the prelude and need no import. Standard modules (`std/io`, `std/math`) and types like `io.IoErr` still require an explicit import in each file. Paths starting with `std/` always refer to built-in modules; unknown `std/` modules (such as `std/ascii`) fail at exit 3. Use `./std/...` to import a local directory named `std`.

Import local files relative to the importing file: `helper :: import "./helper"` or `helper :: import "subfolder/helper"` (with `path/mod.a7` directory fallback). Relative paths and symlinks cannot escape the entry file's directory. Importing the same canonical file twice in one file is an error, though separate files can share a cached module.

A local variable, parameter, loop binding, or match capture cannot shadow an import alias in the same file (semantic exit 6). Struct fields and other files' aliases do not conflict.

## Public and private declarations

Visibility follows name prefixes (see [declarations](declarations.md#aliases-and-visibility)): top-level `_name` declarations are file-private, top-level `__name` names are compiler-reserved (local `__` names are allowed), and other top-level names are public. `pub` marks an export without changing prefix rules, and struct fields remain visible to importers. See [the decision ledger](https://github.com/code5717/a7-py/blob/master/docs/plan/decisions.md).

Nominal types defined in different files stay distinct even if they share the same name.

```a7
pub answer :: fn() i32 {
    ret 42
}
```

## Imports stay local

Imports are not re-exported automatically. If `a.a7` imports `b`, a file importing `a` cannot call `a.b.value()` (semantic exit 6). Either import `b` directly or expose a public wrapper in `a.a7`:

```a7
// a.a7
b :: import "./b"
value :: fn() i32 { ret b.value() }
```

```a7
// main.a7
a :: import "./a"
main :: fn() { result := a.value() }
```

Multi-dot type annotations and struct literals such as `x: a.b.Box` or `a.b.Box{}` fail parsing with exit 5. Filesystem errors during import lookup (such as overlong paths) exit 3 with the OS error and import location.

## Status and restrictions

Status: limited. Per-file scopes, underscore privacy, qualified types and struct literals, selected imports, constant array lengths, and module-owned generic functions work. Parameter, mutable, captured, and aggregate generic-alias origins still have checking gaps.

`std/string`, `std/mem`, and `std/collections` are planned, and there is no package registry. See [standard library](../stdlib.md) for registered operations.

## Evidence

- [a7/module_resolver.py](https://github.com/code5717/a7-py/blob/master/a7/module_resolver.py)
- [test/test_module_path_identity.py](https://github.com/code5717/a7-py/blob/master/test/test_module_path_identity.py)
- [examples/018_modules.a7](https://github.com/code5717/a7-py/blob/master/examples/018_modules.a7)
- [test/test_module_alias_shadowing.py](https://github.com/code5717/a7-py/blob/master/test/test_module_alias_shadowing.py)
- [test/test_file_module_scopes.py](https://github.com/code5717/a7-py/blob/master/test/test_file_module_scopes.py)
- [test/test_module_import_local.py](https://github.com/code5717/a7-py/blob/master/test/test_module_import_local.py)
- [docs/STATUS.md](https://github.com/code5717/a7-py/blob/master/docs/STATUS.md)
- [docs/SPEC.md](https://github.com/code5717/a7-py/blob/master/docs/SPEC.md)

## Related topics

[Language overview](../language.md) · [Current status](../status.md) · [Examples](../examples.md)
