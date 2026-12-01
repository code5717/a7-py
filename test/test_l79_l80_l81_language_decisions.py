"""Tests for L79 (scalar ref auto-read), L80 (char <-> u8 casts), and L81 (string.len)."""

from __future__ import annotations

import pytest
from conftest import compile_program, failure_text


def expect_ok(source: str, tmp_path):
    result = compile_program(source, tmp_path)
    assert int(result.exit_code) == 0, failure_text(result)
    zig_path = tmp_path / "main-debug.zig"
    if zig_path.exists():
        return result, zig_path.read_text(encoding="utf-8")
    return result, ""


def expect_exit6(source: str, tmp_path, fragment: str):
    result = compile_program(source, tmp_path)
    assert int(result.exit_code) == 6, failure_text(result)
    assert fragment.lower() in failure_text(result).lower(), failure_text(result)
    return result


class TestL79ScalarRefAutoRead:
    def test_scalar_ref_param_read_arithmetic_compare_and_return(self, tmp_path):
        source = """
io :: import "std/io"

clamp_inc :: fn(p: ref i32) i32 {
    if p < 100 {
        p += 1
    }
    v: i32 = p
    ret p + v
}

main :: fn() {
    x: i32 = 10
    total := clamp_inc(x)
    io.println("{} {}", x, total)
}
"""
        _, zig = expect_ok(source, tmp_path)
        assert "p.?.* < 100" in zig
        assert "p.?.* +%= 1" in zig
        assert "const v: i32 = p.?.*" in zig
        assert "return (p.?.* +% v)" in zig

    def test_heap_scalar_ref_read_print_and_reference_contexts(self, tmp_path):
        source = """
io :: import "std/io"

main :: fn() {
    p := new i32
    if p == nil { ret }
    p = 5
    q := p
    same := p == q
    v: i32 = p
    eq := p == 5
    neg := -p
    nil_ref: ref i32 = nil
    io.println("{} {} {} {} {} {}", nil_ref, v, same, eq, neg, p + 0)
    del p
}
"""
        _, zig = expect_ok(source, tmp_path)
        assert "const q = p;" in zig
        assert "const same: bool = (p == q);" in zig
        assert "const v: i32 = p.?.*;" in zig
        assert "const eq: bool = (p.?.* == 5);" in zig
        assert "const neg: i32 = (-%p.?.*);" in zig
        assert "p.?.* +% 0" in zig

    def test_auto_read_string_equality_and_float_division_lowering(self, tmp_path):
        source = """
eq_left :: fn(p: ref string, q: string) bool {
    if p == nil { ret false }
    ret p == q
}

neq_right :: fn(a: string, q: ref string) bool {
    if q == nil { ret true }
    ret a != q
}

same_ref :: fn(p: ref string, q: ref string) bool {
    ret p == q
}

div_float :: fn(p: ref f64, q: f64) f64 {
    if p == nil { ret 0.0 }
    if q == 0.0 { ret 0.0 }
    ret p / q
}

main :: fn() {
    s: string = "hi"
    x: f64 = 6.0
    r1 := eq_left(s, "hi")
    r2 := neq_right("hi", s)
    r3 := same_ref(s, s)
    r4 := div_float(x, 2.0)
}
"""
        _, zig = expect_ok(source, tmp_path)
        assert "std.mem.eql(u8, p.?.*, q)" in zig
        assert "!std.mem.eql(u8, a, q.?.*)" in zig
        assert "return (p == q);" in zig
        assert "(p.?.* / q)" in zig
        assert "@divTrunc" not in zig

    def test_scalar_ref_compound_assignment_between_two_refs(self, tmp_path):
        source = """
add_into :: fn(dst: ref i32, src: ref i32) {
    dst += src
}

main :: fn() {
    a: i32 = 3
    b: i32 = 4
    add_into(a, b)
}
"""
        _, zig = expect_ok(source, tmp_path)
        assert "dst.?.* +%= src.?.*;" in zig

    def test_scalar_ref_boolean_condition_and_cast(self, tmp_path):
        source = """
check :: fn(flag: ref bool, n: ref i32) f64 {
    if flag {
        ret cast(f64, n)
    }
    ret 0.0
}

main :: fn() {
    f: bool = true
    x: i32 = 7
    _ := check(f, x)
}
"""
        _, zig = expect_ok(source, tmp_path)
        assert "if (flag.?.*)" in zig
        assert "@floatFromInt(n.?.*)" in zig

    @pytest.mark.parametrize(
        ("source", "fragment"),
        [
            (
                "main :: fn() { p := new i32; v: i32 = p; del p }",
                "non-nil",
            ),
            (
                "main :: fn() { p := new i32; _ := p + 1; del p }",
                "non-nil",
            ),
            (
                "main :: fn() { p := new i32; if p == nil { ret }; del p; v: i32 = p }",
                "moved or deleted",
            ),
            (
                "read_val :: fn(p: ref i32) i32 { ret p }\nmain :: fn() { _ := read_val(nil) }",
                "nil",
            ),
        ],
    )
    def test_scalar_ref_auto_read_preserves_safety_proofs(self, tmp_path, source, fragment):
        expect_exit6(source, tmp_path, fragment)


class TestL80CharU8Casts:
    def test_char_u8_and_proven_int_casts_compile(self, tmp_path):
        source = """
io :: import "std/io"

digit_value :: fn(ch: char) u8 {
    ret cast(u8, ch) - cast(u8, '0')
}

from_code :: fn(n: i32) char {
    if n >= 0 {
        if n <= 255 {
            ret cast(char, n)
        }
    }
    ret 'A'
}

main :: fn() {
    b: u8 = 66
    c1 := cast(char, b)
    c2 := cast(char, 67)
    d := digit_value('7')
    c3 := from_code(68)
    io.println("{} {} {} {}", c1, c2, d, c3)
}
"""
        _, zig = expect_ok(source, tmp_path)
        assert "@as(u8, ch)" in zig
        assert "@as(u8, b)" in zig
        assert "@as(u8, 67)" in zig
        assert "@intCast(n)" in zig

    @pytest.mark.parametrize(
        ("source", "fragment"),
        [
            ("main :: fn() { c: char = 'a'; _ := c + 1 }", "char is not a number"),
            ("main :: fn() { _ := cast(char, -1) }", "cast"),
            ("main :: fn() { _ := cast(char, 256) }", "cast"),
            ("f :: fn(n: i32) char { ret cast(char, n) }\nmain :: fn() { _ := f(65) }", "cast"),
            ("main :: fn() { c: char = 'a'; _ := cast(i32, c) }", "char"),
            ("main :: fn() { _ := cast(char, 1.5) }", "char"),
        ],
    )
    def test_invalid_char_casts_rejected(self, tmp_path, source, fragment):
        expect_exit6(source, tmp_path, fragment)


class TestL81StringLen:
    def test_string_len_property_and_bounds_proof(self, tmp_path):
        source = """
io :: import "std/io"

first_char :: fn(text: string) char {
    i: usize = 0
    if i < text.len {
        ret text[i]
    }
    ret '\\0'
}

main :: fn() {
    s: string = "hello"
    n := "abc".len
    io.println("{} {} {}", s.len, n, first_char(s))
}
"""
        _, zig = expect_ok(source, tmp_path)
        assert "text.len" in zig
        assert "s.len" in zig
        assert '"abc".len' in zig

    def test_string_len_readonly_and_unguarded_index_rejected(self, tmp_path):
        expect_exit6('main :: fn() { s: string = "abc"; s.len = 2 }', tmp_path, "read-only")
        expect_exit6('f :: fn(s: string, i: usize) char { ret s[i] }\nmain :: fn() {}', tmp_path, "index")
