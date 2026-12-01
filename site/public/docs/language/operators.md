---
title: Operators and evaluation
nav: Operators
group: Reference
summary: Arithmetic, logic, precedence, assignment, and numeric restrictions.
order: 13
---

# Operators and evaluation

Arithmetic uses `+`, `-`, `*`, `/`, and `%`. Comparisons use `==`, `!=`, `<`, `<=`, `>`, and `>=`. Boolean logic uses `and`, `or`, and `!` (the lexer also reserves `not`).

## Precedence

Binary precedence, from tightest to loosest (use parentheses when clarity helps):

| Level | Operators | Meaning |
| --- | --- | --- |
| 1 | `* / %` | Product, quotient, remainder |
| 2 | `+ -` | Sum and difference |
| 3 | `<< >>` | Shifts |
| 4 | `< > <= >=` | Ordered comparison |
| 5 | `== !=` | Equality |
| 6 | `&` | Bitwise AND |
| 7 | `^` | Bitwise XOR |
| 8 | `\|` | Bitwise OR |
| 9 | `and` | Logical AND |
| 10 | `or` | Logical OR |

Unary operators are `-value`, `!flag`, and `~bits`. Postfix calls, indexing, slicing, and field access bind tighter than binary and unary operators.

## Assignment

`=` updates a mutable binding. Compound assignments (`+=`, `-=`, `*=`, `/=`, `%=`, `&=`, `|=`, `^=`, `<<=`, `>>=`) follow the same type and safety rules as their base operators.

```a7
a := 10
b := 3
sum := a + b
remainder := a % b
bits := a & b
```

## Division, remainder, and numeric limits

Division and remainder require a proof that the divisor is nonzero. Guard a possibly zero divisor before dividing. When `x` is proven non-negative and `N` is a positive integer constant, `x % N` proves `0 <= x % N < N` for array and slice bounds checks. Signed integer division truncates toward zero. Floating remainder truncates the quotient toward zero: `-5.5 % 2.0` evaluates to `-1.5`, and exact negative division preserves `-0.0`.

Integer `+`, `-`, and `*` (including compound assignments) wrap at the destination width. In release and fast builds, the compiler emits non-wrapping arithmetic when the safety pass proves no overflow can occur; `--no-nonwrap` forces wrapping in both profiles.

Negating an unsigned value (including unsigned generic types) is rejected. Constant shift counts must be non-negative and less than the operand width; dynamic shift safety remains limited.

When binary operands have different integer or float widths, the compiler uses a compatible wider type if one exists, or fits an untyped literal to its peer. Assigning the result to a narrower binding is rejected without an explicit `cast`.

Status: limited. Dynamic shifts and some numeric edge cases remain incomplete.

## Evaluation order

The specification defines left-to-right evaluation for arguments and binary expressions, right-to-left evaluation for assignments, and declaration-order evaluation for struct fields. Some side-effect ordering edge cases remain unverified in the compiler, so avoid depending on side effects across subexpressions.

Logical conditions establish safety facts for later expressions, while mutations and calls can invalidate them. Use explicit guards when proving bounds, nonzero divisors, or non-nil references.

## Arrays and references

Elementwise addition (`a + b`) works on 1D numeric fixed arrays of the same type and length; general tensor broadcasting is not supported. `&` and `*` are strictly bitwise AND and multiplication, never address-of or dereference operators (see [reference parameters](memory.md)).

## Evidence

- [a7/parser.py](https://github.com/code5717/a7-py/blob/master/a7/parser.py)
- [a7/exact_constants.py](https://github.com/code5717/a7-py/blob/master/a7/exact_constants.py)
- [examples/020_operators.a7](https://github.com/code5717/a7-py/blob/master/examples/020_operators.a7)
- [docs/SAFETY_CONTRACT.md](https://github.com/code5717/a7-py/blob/master/docs/SAFETY_CONTRACT.md)
- [docs/SPEC.md](https://github.com/code5717/a7-py/blob/master/docs/SPEC.md)

## Related topics

[Language overview](../language.md) · [Current status](../status.md) · [Examples](../examples.md)
