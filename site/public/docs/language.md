---
title: Language
nav: Language
group: Reference
summary: Syntax, implementation qualifications, and evidence for the A7 language.
order: 9
---

# Language

Start with the [tour](/a7-py/docs/tour.md) for a guided introduction. Use the
reference topics below for exact syntax, restrictions, and evidence. The
[specification](https://github.com/code5717/a7-py/blob/master/docs/SPEC.md)
covers the full language design, including proposals and cut forms that the
compiler does not accept.

## Reference topics

| Topic | What it covers |
| --- | --- |
| [Syntax](/a7-py/docs/language/syntax.md) | Comments, names, keywords, literals, and punctuation |
| [Declarations](/a7-py/docs/language/declarations.md) | Bindings, initialization, scope, and visibility |
| [Types](/a7-py/docs/language/types.md) | Numeric types, inference, conversions, and nil |
| [Operators](/a7-py/docs/language/operators.md) | Arithmetic, logic, precedence, and evaluation |
| [Control flow](/a7-py/docs/language/control-flow.md) | Conditions, loops, labels, matching, and jumps |
| [Functions](/a7-py/docs/language/functions.md) | Parameters, returns, callbacks, and recursion restrictions |
| [Arrays and strings](/a7-py/docs/language/arrays-strings.md) | Storage, slices, indexing, bounds, and text |
| [Aggregate types](/a7-py/docs/language/aggregate-types.md) | Structs, enums, unions, and fields |
| [Generics](/a7-py/docs/language/generics.md) | Type parameters, inference, constraints, and limits |
| [Memory](/a7-py/docs/language/memory.md) | Values, references, allocation, deletion, and safety |
| [Modules](/a7-py/docs/language/modules.md) | Imports, aliases, file modules, and visibility |
| [Builtins](/a7-py/docs/language/builtins.md) | Intrinsics, keyword index, and unavailable operations |

## Reading support labels

- **Supported**: the stated form has implementation and executable evidence.
- **Limited**: the form works with explicit restrictions or known gaps.
- **Unavailable**: the compiler rejects or cannot execute it.
- **Planned**: design intent with no current implementation.
- **Unverified**: existing evidence does not establish executable behavior.

Each label applies to its stated form, not to every combination of features.
The [manifest](/a7-py/docs/manifest.json) records qualifications and evidence,
and the [coverage matrix](https://github.com/code5717/a7-py/blob/master/site/docs/coverage.md)
maps specification headings and compiler inventory to these topics.

## Program shape

Top-level bindings and functions use `::`. Functions use `fn`, explicit
`ret`, and typed parameters.

```a7
io :: import "std/io"

greet :: fn(name: string) {
    io.println("Hello, {}!", name)
}

main :: fn() {
    greet("A7")
}
```

## Declarations

- Top-level constants and functions: `name :: value`
- Mutable locals with inference: `count := 0`
- Explicit type: `count: i32 = 0`

## Float remainder

Float `%` truncates the quotient toward zero and keeps the dividend's sign.
`-5.5 % 2.0` evaluates to `-1.5` in constant expressions and at runtime. Zero
divisors are still rejected.

## Control flow

Use `if`, `while`, `for`, `break`, `continue`, and `match`. A7 bans source
recursion at compile time; rewrite recursive algorithms with loops, index
worklists, or explicit stacks.

```a7
sum_to :: fn(n: usize) usize {
    total: usize = 0
    i: usize = 0
    while i <= n {
        total = total + i
        i = i + 1
    }
    ret total
}
```

Indexed iteration binds a `usize` index:

```a7
for index, value in items {
    // index is usize
}
```

## Types

Supported and limited core types include:

- Explicit-width integers and floats
- `bool`, `char`, and strings
- Fixed arrays and slices
- Structs, enums, and unions (tagged and untagged)
- References with nil checks
- Simple generic functions and structs

Check [Status](/a7-py/docs/status.md) before relying on incomplete or planned
features.

## Imports

Standard library imports use virtual paths:

```a7
io :: import "std/io"
math :: import "std/math"
```

Local file imports emit into one combined Zig file. Cross-module typing and
generic specialization have limits; see [modules](/a7-py/docs/language/modules.md).

## Hard rules

- Source recursion is rejected. Use loops, index worklists, or explicit stacks.
- Use `usize` for sizes, lengths, capacities, and indices.
- Reserve `isize` for signed pointer-sized offsets and position differences.
- `new [N]T` is rejected. Use stack arrays or slices.
- Public reference syntax has no address-of or dereference operators. Pass
  lvalues directly to `ref` parameters.
