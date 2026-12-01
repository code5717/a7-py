"""Regression tests for semantics, generics, recursion-ban, and diagnostic fixes."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import compile_program, expect_exit, expect_ok, failure_text


def _hint_texts(result) -> str:
    """Collect all diagnostic hints from a compilation failure."""
    details = result.failure.details if result.failure else []
    return "\n".join(str(item.get("hint") or "") for item in details)


class TestGenericEscapeRejections:
    def test_global_const_generic_array_escape_rejected(self, tmp_path):
        source = (
            "make :: fn(seed: $T) [2]$T { values: [2]$T = [1, 128]; ret values }\n"
            "saved :: make\n"
            "main :: fn() {}\n"
        )
        expect_exit(source, tmp_path, 6, "Variable 'values'")

    def test_imported_uncalled_generic_escape_rejected(self, tmp_path):
        (tmp_path / "helper.a7").write_text(
            "pub pick :: fn(x: $T) i32 { ret match x { case 128: 1; else: 0 } }\n",
            encoding="utf-8",
        )
        source = 'h :: import "helper"\nmain :: fn() { f := h.pick }\n'
        expect_exit(source, tmp_path, 6, "known generic callable origin")


class TestNestedTrampolineRecursionBan:
    def test_nested_function_passed_to_top_level_trampoline_rejected(self, tmp_path):
        source = """
trampoline :: fn(f: fn(i32) i32, n: i32) i32 {
    ret f(n)
}

main :: fn() {
    inner :: fn(n: i32) i32 {
        if n <= 0 { ret 0 }
        ret trampoline(inner, n - 1)
    }
    _ := inner(3)
}
"""
        expect_exit(source, tmp_path, 6, "Recursion is not allowed: Cycle:")

    def test_cross_block_nested_trampoline_rejected(self, tmp_path):
        source = """
main :: fn() {
    trampoline :: fn(f: fn(i32) i32, n: i32) i32 {
        ret f(n)
    }
    {
        inner :: fn(n: i32) i32 {
            if n <= 0 { ret 0 }
            cb := inner
            ret trampoline(cb, n - 1)
        }
        _ := inner(3)
    }
}
"""
        expect_exit(source, tmp_path, 6, "Recursion is not allowed: Cycle:")

    def test_unused_nested_trampoline_cycle_rejected(self, tmp_path):
        source = """
trampoline :: fn(f: fn(i32) i32, n: i32) i32 {
    ret f(n)
}

main :: fn() {
    inner :: fn(n: i32) i32 {
        if n <= 0 { ret 0 }
        ret trampoline(inner, n - 1)
    }
}
"""
        expect_exit(source, tmp_path, 6, "Recursion is not allowed: Cycle:")

    def test_non_recursive_sibling_nested_functions_with_trampoline_allowed(self, tmp_path):
        source = """
trampoline :: fn(f: fn(i32) i32, n: i32) i32 {
    ret f(n)
}

main :: fn() {
    {
        worker :: fn(n: i32) i32 { ret n + 1 }
        _ := trampoline(worker, 2)
    }
    {
        worker :: fn(n: i32) i32 { ret n + 2 }
        _ := worker(3)
    }
}
"""
        expect_ok(source, tmp_path)


class TestGenericRecordArityAndInstantiation:
    @pytest.mark.parametrize(
        "usage",
        [
            "b: Box",
            "p := new Box",
            "b := Box{value: 1}",
        ],
    )
    def test_uninstantiated_generic_struct_rejected(self, tmp_path, usage):
        source = f"Box :: struct {{ value: $T }}\nmain :: fn() {{ {usage} }}\n"
        expect_exit(source, tmp_path, 6, "takes 1 generic argument")

    def test_uninstantiated_generic_union_init_rejected(self, tmp_path):
        source = (
            "Choice :: union(tag) { some: $T, none: bool }\n"
            "main :: fn() { c := Choice{none: true} }\n"
        )
        expect_exit(source, tmp_path, 6, "takes 1 generic argument")

    @pytest.mark.parametrize(
        "usage",
        [
            "b: Box(i32)",
            "c := Box(i32){x: 1}",
        ],
    )
    def test_extra_type_args_on_non_generic_struct_rejected(self, tmp_path, usage):
        source = f"Box :: struct {{ x: i32 }}\nmain :: fn() {{ {usage} }}\n"
        expect_exit(source, tmp_path, 6, "not generic")

    def test_self_referential_generic_struct_wrong_arity_rejected(self, tmp_path):
        source = (
            "Pair :: struct { next: ref Pair($T), first: $T, second: $U }\n"
            "main :: fn() {}\n"
        )
        expect_exit(source, tmp_path, 6, "Pair takes 2 generic argument")

    def test_self_referential_generic_struct_matching_arity_allowed(self, tmp_path):
        source = (
            "Node($T) :: struct { next: ref Node($T), value: $T }\n"
            "main :: fn() { n: Node(i32) }\n"
        )
        expect_ok(source, tmp_path)


class TestGenericArithmeticAndNegation:
    def test_distinct_generic_params_arithmetic_rejected(self, tmp_path):
        source = (
            "add_diff :: fn(a: $T, b: $U) $T where T: Numeric, U: Numeric { ret a + b }\n"
            "main :: fn() { x: i8 = 1; y: f64 = 2.0; _ := add_diff(x, y) }\n"
        )
        expect_exit(source, tmp_path, 6, "add between $T: Numeric and $U: Numeric")

    def test_generic_param_plus_typed_concrete_rejected(self, tmp_path):
        source = (
            "add_i32 :: fn(a: $T, b: i32) $T where T: Numeric { ret a + b }\n"
            "main :: fn() { x: f64 = 2.0; _ := add_i32(x, 1) }\n"
        )
        expect_exit(source, tmp_path, 6, "add between $T: Numeric and i32")

    def test_unsigned_constraint_negation_rejected(self, tmp_path):
        source = (
            "neg_u :: fn(x: $T) $T where T: Unsigned { ret -x }\n"
            "main :: fn() {}\n"
        )
        expect_exit(source, tmp_path, 6, "Cannot negate unsigned generic type")

    def test_numeric_generic_negation_instantiated_with_unsigned_rejected(self, tmp_path):
        source = (
            "neg_n :: fn(x: $T) $T where T: Numeric { ret -x }\n"
            "main :: fn() { u: u32 = 5; _ := neg_n(u) }\n"
        )
        expect_exit(source, tmp_path, 6, "Cannot negate unsigned type 'u32'")

    def test_signed_and_float_generic_negation_and_constant_add_allowed(self, tmp_path):
        source = """
neg_s :: fn(x: $T) $T where T: Signed { ret -x + 1 }
neg_f :: fn(x: $T) $T where T: Float { ret -x }
main :: fn() {
    a: i32 = 4
    b: f64 = 2.5
    r1 := neg_s(a)
    r2 := neg_f(b)
}
"""
        expect_ok(source, tmp_path)


class TestGenericMatchStringPayloadAndHints:
    def test_generic_option_string_payload_binding_rejected(self, tmp_path):
        source = """
unwrap_some :: fn(x: Option($T), fallback: $T) $T {
    ret match x {
        case .some(v): v
        case .none: fallback
    }
}

main :: fn() {
    y := unwrap_some(Option(string){some: "hello"}, "world")
}
"""
        result = expect_exit(
            source, tmp_path, 6, "case '.some(v)' binds a payload of type 'string' by value"
        )
        hints = _hint_texts(result)
        assert "case .some:" in hints
        assert "swap the endpoints" not in hints

    def test_generic_ref_option_struct_holding_string_rejected(self, tmp_path):
        source = """
Wrap($T) :: struct { text: $T }
check_ref :: fn(x: ref Option($T)) i32 {
    match x {
        case .some(v): { x_copy := v; ret 1 }
        case .none: { ret 0 }
    }
}

main :: fn() {
    opt := Option(Wrap(string)){some: Wrap(string){text: "hi"}}
    _ := check_ref(opt)
}
"""
        expect_exit(source, tmp_path, 6, "holds a string")

    def test_generic_option_i32_and_tag_only_string_match_allowed(self, tmp_path):
        source = """
unwrap_some :: fn(x: Option($T), fallback: $T) $T {
    ret match x {
        case .some(v): v
        case .none: fallback
    }
}

has_some :: fn(x: Option($T)) bool {
    ret match x {
        case .some: true
        case .none: false
    }
}

main :: fn() {
    r1 := unwrap_some(Option(i32){some: 7}, 0)
    r2 := has_some(Option(string){some: "ok"})
}
"""
        expect_ok(source, tmp_path)

    def test_char_arithmetic_hint_suggests_supported_cast(self, tmp_path):
        for body in ("c: char = 'a'; d := c + 1", "c: char = 'a'; c += 1"):
            result = expect_exit(f"main :: fn() {{ {body} }}\n", tmp_path, 6, "char is not a number")
            text = failure_text(result)
            assert "convert with cast(u8, c)" in text
        expect_ok("main :: fn() { c: char = 'a'; b := cast(u8, c) }\n", tmp_path)


class TestImmutableArraySliceReadLine:
    def test_slice_of_immutable_array_param_into_read_line_rejected(self, tmp_path):
        source = """
io :: import "std/io"

read_into :: fn(arr: [4]u8) {
    s := arr[0..4]
    _ := io.read_line(s)
}

main :: fn() {}
"""
        expect_exit(source, tmp_path, 6, "immutable array")

    def test_direct_slice_of_immutable_array_param_into_read_line_rejected(self, tmp_path):
        source = """
import "std/io" { read_line }

read_into :: fn(arr: [4]u8) {
    _ := read_line(arr[0..4])
}

main :: fn() {}
"""
        expect_exit(source, tmp_path, 6, "immutable array")

    def test_mutable_local_array_and_slice_param_into_read_line_allowed(self, tmp_path):
        source = """
io :: import "std/io"

read_slice :: fn(buf: []u8) Result(usize, io.IoErr) {
    ret io.read_line(buf)
}

read_len :: fn(arr: [4]u8) usize {
    s := arr[0..4]
    ret s.len
}

main :: fn() {
    buf: [8]u8
    s := buf[0..]
    r1 := io.read_line(s)
    r2 := read_slice(buf[0..])
    r3 := read_len([1, 2, 3, 4])

    initialized: [4]u8 = [0, 0, 0, 0]
    r4 := io.read_line(initialized[0..])
    initialized = [1, 2, 3, 4]
    r5 := io.read_line(initialized[0..])
}
"""
        expect_ok(source, tmp_path)

    def test_literal_slice_variable_into_read_line_still_rejected(self, tmp_path):
        source = """
io :: import "std/io"

main :: fn() {
    bytes: [4]u8 = [0, 0, 0, 0]
    ro :: [cast(u8, 0), cast(u8, 0), cast(u8, 0), cast(u8, 0)]
    s := ro[0..]
    _ := io.read_line(s)
    r1 := io.read_line(bytes[0..])
}
"""
        expect_exit(source, tmp_path, 6, "immutable array")
