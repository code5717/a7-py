---
title: Syntax and lexical structure
nav: Syntax
group: Reference
summary: Source files, comments, identifiers, literals, escapes, and punctuation.
order: 10
---

# Syntax and lexical structure

A7 source files are UTF-8 and use the `.a7` extension. Indent with spaces; tabs outside string or character literals are rejected. Newlines or semicolons end statements. The tokenizer strips a leading UTF-8 byte-order mark.

## Comments and names

`//` and `#` begin line comments. `/* ... */` block comments nest, and an unclosed block comment reports an error at its opening delimiter.

Identifiers are case-sensitive. Ordinary identifiers start with an ASCII letter or underscore, followed by ASCII letters, digits, or underscores. Top-level `_name` declarations are private to their file, and top-level `__name` declarations are reserved for the compiler. Identifiers and numeric literals are limited to 100 characters.

```a7
// A line comment
/* Outer comment /* nested comment */ */
answer := 42
```

## Literals and escapes

| Kind | Spellings | Notes |
| --- | --- | --- |
| Integer | `42`, `0x2A`, `0o52`, `0b101010`, `1_000` | Must fit its destination type |
| Float | `3.14`, `.5`, `1.`, `2.71e10` | Subject to numeric conversion and range rules |
| Boolean | `true`, `false` | Type `bool` |
| Character | `'a'`, `'\n'`, `'\x41'` | One byte, 0 through 255 |
| String | `"hello"`, `"a\nb"` | Slicing yields `[]char` |
| Nil | `nil` | Reference types only, never arrays or value structs |

Supported escape sequences are `\n`, `\t`, `\r`, `\\`, `\'`, `\"`, `\0`, and `\xHH` (two hex digits). Unknown escapes are rejected.

## Punctuation and reserved words

Parentheses group expressions and call arguments. Braces delimit blocks and struct or aggregate literals. Brackets denote arrays, indexing, and slices.

- `:` specifies a type, `::` declares a constant, and `:=` declares an inferred variable.
- `.` selects a struct field, enum variant, or imported member.
- `..` separates slice bounds and range patterns. User variadic syntax (`..`) is cut.
- `$T` names a generic type parameter.
- `@` introduces intrinsics (such as `@type_set`) or loop labels (`@outer`).

The [keyword index](builtins.md#keyword-index) lists all reserved keywords. Some words in [the specification](https://github.com/code5717/a7-py/blob/master/docs/SPEC.md), such as `cast`, are context-sensitive identifiers rather than lexer keywords.

## Status and restrictions

Status: supported for ASCII identifiers and literals. Character literals above code point 255 are rejected; string literals may contain UTF-8 text. Parser grammar and AST node lists in the specification describe compiler internals, not guaranteed runnable features.

## Evidence

- [a7/tokens.py](https://github.com/code5717/a7-py/blob/master/a7/tokens.py)
- [a7/parser.py](https://github.com/code5717/a7-py/blob/master/a7/parser.py)
- [examples/003_comments.a7](https://github.com/code5717/a7-py/blob/master/examples/003_comments.a7)
- [examples/019_literals.a7](https://github.com/code5717/a7-py/blob/master/examples/019_literals.a7)
- [docs/SPEC.md](https://github.com/code5717/a7-py/blob/master/docs/SPEC.md)

## Related topics

[Language overview](../language.md) · [Current status](../status.md) · [Examples](../examples.md)
