"""Regression tests for backend, compiler pipeline, and CLI audit fixes."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from a7.ast_preprocessor import ASTPreprocessor
from a7.compile import A7Compiler, CompileMode, ExitCode, OutputFormat
from conftest import expect_ok


ROOT = Path(__file__).resolve().parents[1]


def _emit_zig(source: str, tmp_path, *, is_library: bool = False) -> str:
    result = expect_ok(source, tmp_path, is_library=is_library)
    return Path(result.output_path).read_text(encoding="utf-8")


def _extract_zig_fn_body(zig: str, fn_name: str) -> str:
    match = re.search(rf"fn {re.escape(fn_name)}\b[^{{]*\{{", zig)
    assert match is not None, f"missing function {fn_name} in:\n{zig}"
    start = match.end()
    depth = 1
    idx = start
    while idx < len(zig) and depth > 0:
        if zig[idx] == "{":
            depth += 1
        elif zig[idx] == "}":
            depth -= 1
        idx += 1
    assert depth == 0, f"unclosed body for {fn_name}"
    return zig[start : idx - 1]


def test_nested_functions_in_sibling_blocks_do_not_collide(tmp_path):
    zig = _emit_zig(
        """
        io :: import "std/io"

        main :: fn() {
            {
                f :: fn() i32 { ret 1 }
                io.println("{}", f())
            }
            {
                f :: fn() i32 { ret 2 }
                g :: fn() i32 { ret f() }
                io.println("{}", g())
            }
        }
        """,
        tmp_path,
    )
    fn_matches = re.findall(r"fn (__a7_fn_f_\d+)\(\) i32 \{\s*return (\d+);", zig)
    assert len(fn_matches) == 2, zig
    by_return = {ret_val: name for name, ret_val in fn_matches}
    assert set(by_return) == {"1", "2"}

    g_match = re.search(r"fn (__a7_fn_g_\d+)\(\) i32", zig)
    assert g_match is not None, zig
    g_body = _extract_zig_fn_body(zig, g_match.group(1))
    assert f"return {by_return['2']}();" in g_body
    assert f"{by_return['1']}()" not in g_body

    main_body = _extract_zig_fn_body(zig, "__a7_user_main")
    assert f"{by_return['1']}()" in main_body
    assert f"{g_match.group(1)}()" in main_body


def test_nested_function_shadowing_outer_block_and_local_var(tmp_path):
    zig = _emit_zig(
        """
        io :: import "std/io"

        main :: fn() {
            f :: fn() i32 { ret 10 }
            {
                f :: fn() i32 { ret 20 }
                g :: fn() i32 { ret f() }
                io.println("{}", g())
            }
            {
                f := 30
                io.println("{}", f)
            }
            h :: fn() i32 { ret f() }
            io.println("{}", h())
        }
        """,
        tmp_path,
    )
    fn_matches = re.findall(r"fn (__a7_fn_f_\d+)\(\) i32 \{\s*return (\d+);", zig)
    by_return = {ret_val: name for name, ret_val in fn_matches}
    assert set(by_return) == {"10", "20"}

    g_name = re.search(r"fn (__a7_fn_g_\d+)\(\) i32", zig).group(1)
    h_name = re.search(r"fn (__a7_fn_h_\d+)\(\) i32", zig).group(1)
    assert f"return {by_return['20']}();" in _extract_zig_fn_body(zig, g_name)
    assert f"return {by_return['10']}();" in _extract_zig_fn_body(zig, h_name)


def test_block_scoped_untyped_constants_do_not_leak(tmp_path):
    zig = _emit_zig(
        """
        Buf($N: usize) :: struct {
            data: [N]u8
        }

        main :: fn() {
            SIZE :: 8
            x: Buf(SIZE)
            {
                SIZE :: 16
                y: Buf(SIZE)
            }
            z: Buf(SIZE)
        }
        """,
        tmp_path,
    )
    assert "const x: Buf(8)" in zig
    assert "const y: Buf(16)" in zig
    assert "const z: Buf(8)" in zig


def test_sibling_block_untyped_constant_restores_top_level_binding(tmp_path):
    zig = _emit_zig(
        """
        SIZE :: 4
        Buf($N: usize) :: struct {
            data: [N]u8
        }

        main :: fn() {
            {
                SIZE :: 12
                a: Buf(SIZE)
            }
            b: Buf(SIZE)
        }
        """,
        tmp_path,
    )
    assert "const a: Buf(12)" in zig
    assert "const b: Buf(4)" in zig


def test_slice_element_writes_keep_slice_binding_const(tmp_path):
    zig = _emit_zig(
        """
        Point :: struct {
            x: i32
        }

        main :: fn() {
            arr := [1, 2, 3]
            s := arr[0..]
            s[0] = 99

            rebound := arr[0..]
            rebound = arr[1..]

            p := new Point
            if p != nil {
                p.x = 7
                del p
            }
        }
        """,
        tmp_path,
    )
    assert "var arr:" in zig
    assert "const s:" in zig
    assert "var s:" not in zig
    assert "var rebound:" in zig
    assert "const p =" in zig
    assert "var p " not in zig
    assert "var p:" not in zig


def test_slicing_array_literal_wraps_with_typed_array_literal(tmp_path):
    zig = _emit_zig(
        """
        main :: fn() {
            s := [1, 2, 3][0..2]
        }
        """,
        tmp_path,
    )
    assert "([3]i32{ 1, 2, 3 })[0..2]" in zig
    assert ".{ 1, 2, 3 }[0..2]" not in zig


def test_unused_generic_type_params_emit_discard_name(tmp_path):
    zig = _emit_zig(
        """
        Pair($T, $U) :: struct {
            val: $T
        }

        Opt($T, $U) :: union(tag) {
            some: $T
            none: i32
        }

        Both($A, $B) :: struct {
            first: $A
            second: $B
        }

        keep_first($T, $U) :: fn(x: $T) $T {
            ret x
        }

        main :: fn() {
            p := Pair(i32, bool){ val: 42 }
            o := Opt(i32, bool){ some: 1 }
            b := Both(i32, bool){ first: 1, second: true }
        }
        """,
        tmp_path,
    )
    assert "fn Pair(comptime T: type, comptime _: type) type" in zig
    assert "fn Opt(comptime T: type, comptime _: type) type" in zig
    assert "fn Both(comptime A: type, comptime B: type) type" in zig
    assert "fn keep_first(comptime T: type, comptime _: type, x: T) T" in zig


def test_lib_mode_with_io_omits_main_wrapper(tmp_path):
    zig = _emit_zig(
        """
        io :: import "std/io"

        pub greet :: fn() {
            io.println("hi")
        }
        """,
        tmp_path,
        is_library=True,
    )
    assert "pub fn greet() void" in zig
    assert "var __a7_io: ?std.Io = null;" in zig
    assert "pub fn main(" not in zig
    assert "__a7_user_main" not in zig


def test_empty_output_flag_rejected_with_usage_exit(tmp_path):
    src = tmp_path / "probe.a7"
    src.write_text("main :: fn() {}\n", encoding="utf-8")
    default_zig = tmp_path / "probe.zig"

    for args in (
        [str(src), "-o", ""],
        [str(src), "--output", ""],
        [str(src), "--mode", "semantic", "-o", ""],
        ["build", str(src), "-o", ""],
    ):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "main.py"), *args],
            cwd=tmp_path,
            capture_output=True,
            text=True,
        )
        assert proc.returncode == ExitCode.USAGE, (args, proc.returncode, proc.stderr)
        assert not default_zig.exists(), f"unexpected output file created for {args}"

    compiler = A7Compiler(mode=CompileMode.COMPILE, output_format=OutputFormat.JSON)
    result = compiler.compile_file_detailed(str(src), "")
    assert result.exit_code == ExitCode.USAGE
    assert not result.ok
    assert not default_zig.exists()


def test_preprocessor_exception_caught_as_codegen_stage_failure(tmp_path, monkeypatch):
    src = tmp_path / "ok.a7"
    src.write_text("main :: fn() {}\n", encoding="utf-8")

    # Fault-injection mock at the ASTPreprocessor boundary to verify stage-7 handling.
    def explode(self, ast):
        raise RuntimeError("injected preprocessor failure")

    monkeypatch.setattr(ASTPreprocessor, "process", explode)

    compiler = A7Compiler(mode=CompileMode.PIPELINE, output_format=OutputFormat.JSON)
    result = compiler.compile_file_detailed(str(src))
    assert result.exit_code == ExitCode.CODEGEN
    assert not result.ok
    assert result.stages["codegen"]["ok"] is False
    assert result.failure is not None
    assert result.failure.category == "codegen"
    payload = compiler.to_json_payload(result)
    assert payload["exit_code"] == ExitCode.CODEGEN
    assert payload["stages"]["codegen"]["ok"] is False
    assert json.loads(json.dumps(payload))["error"]["category"] == "codegen"


def test_local_variable_shadowing_outer_nested_function_rejects_capture(tmp_path):
    src = tmp_path / "shadow.a7"
    src.write_text(
        """
other :: fn() i32 { ret 2 }

main :: fn() {
    f :: fn() i32 { ret 1 }
    {
        f := other
        g :: fn() i32 { ret f() }
        _ := g()
    }
}
""",
        encoding="utf-8",
    )
    compiler = A7Compiler(mode=CompileMode.COMPILE, output_format=OutputFormat.JSON)
    result = compiler.compile_file_detailed(str(src), str(tmp_path / "shadow.zig"))
    assert result.exit_code == ExitCode.CODEGEN
    assert not result.ok
    assert result.failure is not None
    assert "uses 'f' from the enclosing function" in result.failure.message
