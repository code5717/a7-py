"""Regression tests for A7Compiler.compile_project and compile_a7_project."""

from __future__ import annotations

from a7.compile import A7Compiler, CompileMode, compile_a7_project


def test_compile_a7_project_succeeds_with_entry_and_library_module(tmp_path):
    project_dir = tmp_path / "proj"
    output_dir = tmp_path / "build"
    project_dir.mkdir()

    # Helper module defines no top-level `main` (only a comment and a nested local fn).
    (project_dir / "helper.a7").write_text(
        """\
// Not an entry point: main :: fn()
add :: fn(a: i32, b: i32) i32 {
    main :: fn(v: i32) i32 {
        ret v + 1
    }
    ret main(a) + b - 1
}
""",
        encoding="utf-8",
    )
    (project_dir / "main.a7").write_text(
        """\
io :: import "std/io"
helper :: import "./helper"

main :: fn() {
    io.println("{}", helper.add(20, 22))
}
""",
        encoding="utf-8",
    )

    assert compile_a7_project(str(project_dir), str(output_dir)) is True

    main_zig = (output_dir / "main.zig").read_text(encoding="utf-8")
    helper_zig = (output_dir / "helper.zig").read_text(encoding="utf-8")
    assert "pub fn main(" in main_zig
    assert "module_helper__add(20, 22)" in main_zig
    assert "pub fn main(" not in helper_zig
    assert "fn add(" in helper_zig


def test_compile_project_restores_is_library_flag(tmp_path):
    project_dir = tmp_path / "proj"
    output_dir = tmp_path / "build"
    project_dir.mkdir()

    (project_dir / "lib.a7").write_text(
        "double :: fn(x: i32) i32 { ret x * 2 }\n",
        encoding="utf-8",
    )

    compiler = A7Compiler(mode=CompileMode.COMPILE, is_library=False)
    assert compiler.compile_project(str(project_dir), str(output_dir)) is True
    assert compiler.is_library is False
    assert (output_dir / "lib.zig").is_file()


def test_compile_project_fails_when_library_module_has_parse_error(tmp_path):
    project_dir = tmp_path / "proj"
    output_dir = tmp_path / "build"
    project_dir.mkdir()

    (project_dir / "broken.a7").write_text("bad :: fn( { }\n", encoding="utf-8")
    (project_dir / "main.a7").write_text("main :: fn() { }\n", encoding="utf-8")

    assert compile_a7_project(str(project_dir), str(output_dir)) is False
