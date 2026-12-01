---
title: A7 tour
nav: Tour
group: Getting started
summary: Learn declarations, arrays, control flow, references, and generics through runnable examples.
order: 2
---

# A7 tour

Start with [installation](/a7-py/docs/start.md). Each code block below is an
excerpt from a complete example, not a standalone file. Run the tour from the
repository root:

```bash
uv run a7 run examples/037_language_tour.a7
```

Compare these excerpts with the
[complete source](https://github.com/code5717/a7-py/blob/master/examples/037_language_tour.a7)
and [expected output](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/037_language_tour.out).

## 1. Declare values

```a7
name: string = "A7"
version := 1
io.println("{} tour v{}", name, version)
```

`: Type =` declares a variable with an explicit type, and `:=` infers its type.
`::` introduces constants and named declarations such as functions. This excerpt
prints `A7 tour v1`. Change the string and run the file again.
See [declarations](/a7-py/docs/language/declarations.md).

## 2. Work with arrays and slices

```a7
numbers: [5]i32 = [3, 5, 8, 13, 21]
middle := numbers[1..4]
total := 0
for value in middle {
    total += value
}
io.println("slice total = {}", total)
```

`[5]i32` holds five integers. The slice `numbers[1..4]` selects indices 1, 2,
and 3 (the upper bound is exclusive), so this prints `slice total = 26`. Slices
view existing storage. Use `usize` for index variables and lengths.
See [arrays and strings](/a7-py/docs/language/arrays-strings.md).

## 3. Pass structured values

```a7
Point :: struct {
    x: i32
    y: i32
}

area :: fn(point: Point) i32 {
    ret point.x * point.y
}
```

Struct literals name every field: `Point{x: 6, y: 7}` gives `area = 42`. `ret`
returns a value from the function.
See [aggregate types](/a7-py/docs/language/aggregate-types.md) and
[functions](/a7-py/docs/language/functions.md).

## 4. Choose branches and repeat work

```a7
countdown := 3
while countdown > 0 {
    io.println("countdown {}", countdown)
    countdown -= 1
}
```

This loop prints countdown lines for 3, 2, and 1. The tour file also matches an
enum with one `case` per variant. Source recursion is banned, including mutual
recursion and function-pointer alias cycles; use loops or explicit worklists
instead. See [control flow](/a7-py/docs/language/control-flow.md).

## 5. Update through a reference

```a7
bump :: fn(value: ref i32) {
    value += 1
}
```

Declared locals are mutable, so you can pass a variable directly to a `ref`
parameter:

```a7
counter: i32 = 41
bump(counter)
io.println("counter = {}", counter)
```

This prints `counter = 42`. A7 has no address-of or dereference operators. The
tour file also allocates a struct with `new`, checks it against `nil`, and
registers cleanup with `defer del`. Lifetime and alias checks remain partial.
See [memory](/a7-py/docs/language/memory.md).

## 6. Reuse a generic function

Generics are shown in their own example:

```bash
uv run a7 run examples/014_generics.a7
```

```a7
identity($T) :: fn(value: $T) $T {
    ret value
}
```

Inside `main`, `identity(7)` returns `7` and `identity("ok")` returns `"ok"`,
with `$T` inferred at each call. `014_generics.a7` also instantiates
`Box(i32)`, nested boxes, `Pair(i32, string)`, and `where T: Integer`
constraints. Direct top-level specialization works, while arbitrary call-chain
and cross-module propagation have limits. See
[014_generics.a7](https://github.com/code5717/a7-py/blob/master/examples/014_generics.a7),
[014_generics.out](https://github.com/code5717/a7-py/blob/master/test/fixtures/golden_outputs/014_generics.out),
and [generics](/a7-py/docs/language/generics.md).

## Next examples

Browse the [example index](/a7-py/docs/examples.md) for callbacks, iterative
linked lists and trees, sorting, text analysis, and small reporting programs, or
read the [language reference](/a7-py/docs/language.md) for exact rules.
