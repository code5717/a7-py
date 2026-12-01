---
title: Arrays, slices, and strings
nav: Arrays and strings
group: Reference
summary: Fixed arrays, slice views, strings, bounds, and planned tensor work.
order: 16
---

# Arrays, slices, and strings

Fixed arrays own a compile-time number of elements. Slices view a contiguous range of existing storage. Strings hold byte data; slice or iterate them to inspect characters. Use `usize` for all index and bound variables.

## Fixed and nested arrays

```a7
numbers: [5]i32 = [10, 20, 30, 40, 50]
matrix: [2][2]i32 = [[1, 2], [3, 4]]
zeroes: [4]u8
```

An array length can be an integer literal or a constant alias such as `N :: 3`. General constant-expression bounds have limited support.

An array literal must match the declared length and element type, including nested literals. A fixed array without an initializer is zero-initialized. Scalar-fill syntax (`filled: [3]i32 = 7`) is rejected; use a full element literal or a loop. `nil` cannot initialize an array.

Indexed iteration (`for index, value in numbers`) binds a `usize` index. Elementwise addition (`left + right`) works on 1D numeric fixed arrays of the same type and length.

## Indexing through fixed-array references

You can read and assign primitive elements through `ref [N]T` (including nested fixed arrays and compound assignments like `+=`) using a `usize` or literal index, once the safety pass can prove the reference is non-nil and `0 <= index < N`.

Reachable `nil` or out-of-bounds accesses fail at semantic exit 6 in both executable and library modes. Branch guards (`if arr != nil`, `if flag`), simple constant-boolean helpers, and uncaptured local boolean variables can supply guard facts, while assignments and loop mutations invalidate stale facts. Slicing through `ref [N]T`, effectful index expressions, and general reference-element ownership remain unsupported.

## Array storage

1. The fixed array owns four elements, `[10, 20, 30, 40]`, at positions 0 through 3.
2. The slice `array[1..3]` refers to positions 1 and 2 in that same storage.
3. The view contains 20 and 30. Its length is 2, and its end bound excludes position 3.

The slice is a view, not a new owned array. Keep the backing storage alive while using it.

## Slices and bounds

A slice type is `[]T`. `values[start..end]` selects elements from `start` up to (not including) `end`; omit `start` or `end` to default to `0` or `.len`. Bounds must satisfy `0 <= start <= end <= len`, and indexing requires `0 <= index < len`.

| Storage or view | Positions | Meaning |
| --- | --- | --- |
| Array `[10, 20, 30, 40]` | 0, 1, 2, 3 | Four owned elements |
| Slice `array[1..3]` | 1, 2 in the backing array | View containing 20 and 30 |
| Slice length | 2 | Number of elements in the view |

An inferred slice binding keeps its `[]T` type even when initialized from a fixed array, so a mutable slice variable can be reassigned to a slice of another length:

```a7
backing: [3]i32 = [7, 8, 9]
state := backing[0..3]
state = backing[1..2]
// state.len is 1; state[0] is 8
```

A slice must not outlive its backing array. Full lifetime and alias checks remain incomplete, so compilation alone does not prove lifetime safety.

## Strings and characters

`string` stores bytes from UTF-8 source literals. `char` holds one byte (0 through 255). Slicing a `string` produces `[]char`, not a new `string`. See [syntax](syntax.md#literals-and-escapes) for escape sequences.

Slices expose `.len`, and `string` exposes read-only `text.len` (`usize` byte length). `std/string` and broader string helpers are planned.

## Current operations together

This complete program indexes a slice with `usize`, reads its length, adds two fixed arrays, and iterates a string slice:

```a7
io :: import "std/io"

main :: fn() {
    numbers: [4]i32 = [10, 20, 30, 40]
    middle := numbers[1..3]
    index: usize = 0
    io.println("{} {}", middle[index], middle.len)

    left: [2]f64 = [1.0, 2.0]
    right: [2]f64 = [3.0, 4.0]
    sum: [2]f64 = left + right
    io.println("{} {}", sum[0], sum[1])

    text: string = "A7"
    prefix := text[0..1]
    for ch in prefix {
        io.print("{}", ch)
    }
    io.println(" {} {}", prefix.len, text.len)
}
```

Expected stdout:

```text
20 2
4 6
A 1 2
```

## Runtime slice bounds and element tracking

For a `usize` index, `if index < items.len { ... }` proves an index into that same slice or string binding inside the branch, and `x % N` (with non-negative `x` and positive constant `N`) proves `< N`. Reassigning the slice, passing it for mutation, or executing a side-effecting index or slice expression refreshes or invalidates that proof. Comparisons across unrelated slices or aliases are not tracked.

Writes to a fixed array at a literal index track that slot's identity, while dynamic-index array writes discard obsolete tracked element aliases and length relations across matching prefixes.

## Planned array programming

Status: limited. Tensor types, broadcasting, reshaping, reductions, autodiff, neural-network primitives, memory-layout controls, SIMD annotations, GPU movement, and multi-axis indexing are planned in [the array programming proposal](https://github.com/code5717/a7-py/blob/master/docs/design/array-programming.md), not implemented APIs.

Heap fixed arrays (`new [N]T`) are rejected. Use stack fixed arrays (`[N]T`) or slices (`[]T`).

## Evidence

- [examples/012_arrays.a7](https://github.com/code5717/a7-py/blob/master/examples/012_arrays.a7)
- [examples/034_string_utils.a7](https://github.com/code5717/a7-py/blob/master/examples/034_string_utils.a7)
- [examples/035_matrix.a7](https://github.com/code5717/a7-py/blob/master/examples/035_matrix.a7)
- [docs/SAFETY_CONTRACT.md](https://github.com/code5717/a7-py/blob/master/docs/SAFETY_CONTRACT.md)
- [docs/STATUS.md](https://github.com/code5717/a7-py/blob/master/docs/STATUS.md)

## Related topics

[Language overview](../language.md) · [Current status](../status.md) · [Examples](../examples.md)
