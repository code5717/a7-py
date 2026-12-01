---
title: Memory and references
nav: Memory
group: Reference
summary: Allocation, references, nil guards, cleanup, and safety enforcement.
order: 19
---

# Memory and references

Values copy by value. Heap allocations use `new T` and require explicit cleanup with `del` or `defer del`. A7 is not a sandbox, and its safety pass does not enforce full ownership or lifetimes yet.

## Allocation and nil guards

`new` returns a reference that may be `nil`. Check for `nil` before accessing fields, and schedule cleanup with `defer del`:

```a7
value_box := new Box
if value_box == nil {
    io.println("allocation failed")
    ret
}
defer del value_box
value_box.value = 42
```

The early return proves `value_box` is non-nil on the remaining path. Unchecked reference field access is rejected.

## Reference access

1. `new Box` produces a reference that may be nil.
2. The nil branch exits before any field access.
3. The surviving branch accesses `value_box.value` and schedules `defer del value_box`.

The guard supplies the non-nil fact used by the safety pass. Cleanup ends the allocation lifetime; complete alias analysis remains unfinished.

## Reference parameters

Pass an ordinary lvalue to a `ref T` parameter; the compiler handles referencing internally. Access fields through `.` after a `nil` check. There is no public address-of or dereference operator, and no separate borrow/mutate/consume parameter mode.

| Step | Binding or storage | Effect |
| --- | --- | --- |
| Caller declares `counter` | Value struct in caller storage | Owns the current field value |
| Caller uses `increment(counter)` | Function accepts `ref Counter` | Compiler passes checked access to that storage |
| Callee updates `counter.value` | Same field in caller storage | Caller observes the update |

This complete program prints `42`:

```a7
io :: import "std/io"

Counter :: struct {
    value: i32
}

increment :: fn(counter: ref Counter) {
    counter.value += 1
}

main :: fn() {
    counter := Counter{value: 0}
    counter.value = 41
    increment(counter)
    io.println("{}", counter.value)
}
```

After a nil guard, scalar references such as `n: ref usize` or `p := new i32` accept both writes (`n = 3`) and typed value-context reads (typed bindings, arithmetic, comparisons, returns, scalar arguments, `cast`, and boolean conditions), while `q := p`, `p == nil`, `p == q`, `del p`, `ref T` arguments, and `io.println("{}", p)` keep reference semantics.

## Deletion, defer, and lifetimes

`del` frees a supported heap allocation, and `defer` schedules cleanup at scope exit (`defer del ptr`). Direct reference aliases share deletion state: freeing an allocation invalidates tracked aliases until reassigned, and double-delete or use-after-delete fails semantic checking.

Branch joins, loop mutations, reference calls, and deferred actions can invalidate earlier nil or liveness facts, so re-check references after state changes. Read-only helpers called from `main` are also checked for reachable nil field reads across branches and defers (semantic exit 6).

Full alias tracking and lifetime enforcement remain incomplete across general array/slice paths, nested aggregates, and borrowed values. Slices must not outlive their backing arrays, and references must not outlive their referents. Compiled programs do not implicitly deep-copy reference fields.

## Safety checks and remaining gaps

| Operation | Current required evidence |
| --- | --- |
| Cast | Classified primitive conversion and safe range |
| Division or remainder | Nonzero divisor |
| Index | Valid `usize` or non-negative literal and in-bounds position |
| Slice | Ordered bounds within the length |
| Reference field access | Non-nil reference |
| Backend lowering | Approval for that particular operation |
| Tracked reference use after deletion | Referenced allocation has not been deleted |

Status: limited. Union discriminant proofs and full ownership/lifetime analysis remain unfinished. See [the safety contract](https://github.com/code5717/a7-py/blob/master/docs/SAFETY_CONTRACT.md) for verified checks and open gaps.

## Planned memory model

Automatic memory management and non-null reference types are planned, not part of today's `ref T` semantics. Heap fixed arrays (`new [N]T`) are rejected; use stack arrays or slices instead.

## Evidence

- [examples/011_memory.a7](https://github.com/code5717/a7-py/blob/master/examples/011_memory.a7)
- [examples/013_pointers.a7](https://github.com/code5717/a7-py/blob/master/examples/013_pointers.a7)
- [examples/024_defer.a7](https://github.com/code5717/a7-py/blob/master/examples/024_defer.a7)
- [docs/SAFETY_CONTRACT.md](https://github.com/code5717/a7-py/blob/master/docs/SAFETY_CONTRACT.md)
- [docs/plan/memory.md](https://github.com/code5717/a7-py/blob/master/docs/plan/memory.md)

## Related topics

[Language overview](../language.md) · [Current status](../status.md) · [Examples](../examples.md)
