"""Regression tests for frontend audit fixes."""

from io import StringIO
import json
import subprocess
import sys
from pathlib import Path

import pytest
from rich.console import Console

from a7.ast_nodes import ASTNode, NodeKind
from a7.ast_preprocessor import ASTPreprocessor
from a7.compile import ExitCode
from a7.errors import ErrorFormatter, SourceSpan, TokenizerError, TokenizerErrorType
from a7.formatters.ast_walk import iter_children
from a7.formatters.console_formatter import ConsoleFormatter
from a7.module_resolver import ModuleResolver
from a7.parser import Parser, parse_a7
from a7.tokens import MAX_IDENTIFIER_LENGTH, TokenType, Tokenizer
from conftest import expect_exit, expect_ok


ROOT = Path(__file__).resolve().parents[1]


def test_inline_struct_init_normalizes_positional_and_reorders_fields(tmp_path):
    source = """
step :: fn(x: i32) i32 { ret x }
main :: fn() {
    pos := struct { a: i32, b: i32 }{ 1, 2 }
    rev := struct { a: i32, b: i32 }{ b: step(2), a: step(1) }
    total := pos.a + pos.b + rev.a + rev.b
}
"""
    program = parse_a7(source)
    ASTPreprocessor().process(program)

    main_fn = program.declarations[1]
    pos_init = main_fn.body.statements[0].value
    rev_init = main_fn.body.statements[1].value
    assert [fi.name for fi in pos_init.field_inits] == ["a", "b"]
    assert [fi.name for fi in rev_init.field_inits] == ["a", "b"]
    assert rev_init.field_inits[0].value.arguments[0].literal_value == 1
    assert rev_init.field_inits[1].value.arguments[0].literal_value == 2

    result = expect_ok(source, tmp_path)
    zig_code = Path(result.output_path).read_text(encoding="utf-8")
    assert ".{ .a = 1, .b = 2 }" in zig_code
    assert ".{ .a = step(1), .b = step(2) }" in zig_code


def test_where_clause_rejects_unseparated_same_line_declaration(tmp_path):
    expect_exit(
        "f :: fn(x: $T) $T where T: Numeric main :: fn() {}\n",
        tmp_path,
        ExitCode.PARSE,
        "where-clause constraint",
    )
    expect_exit(
        "f :: fn(x: $T) $T where T == i32 main :: fn() {}\n",
        tmp_path,
        ExitCode.PARSE,
        "Expected function body",
    )
    expect_ok(
        "P($T) :: struct { x: $T } where T: Numeric\nmain :: fn() {}\n",
        tmp_path,
    )


def test_const_array_literal_parses_while_array_type_alias_stays_type(tmp_path):
    program = parse_a7(
        "ARR :: [1, 2, 3]\n"
        "Vec :: [3]i32\n"
        "main :: fn() {\n"
        "    LOCAL :: [4, 5]\n"
        "}\n"
    )
    assert program.declarations[0].kind == NodeKind.CONST
    assert program.declarations[0].value.kind == NodeKind.ARRAY_INIT
    assert program.declarations[1].kind == NodeKind.TYPE_ALIAS
    assert program.declarations[1].value.kind == NodeKind.TYPE_ARRAY
    local_const = program.declarations[2].body.statements[0]
    assert local_const.kind == NodeKind.CONST
    assert local_const.value.kind == NodeKind.ARRAY_INIT

    expect_ok(
        "ARR :: [1, 2, 3]\n"
        "main :: fn() {\n"
        "    LOCAL :: [4, 5]\n"
        "    total := ARR[0] + LOCAL[1]\n"
        "}\n",
        tmp_path,
    )


def test_zero_arg_fn_type_alias_returning_inline_struct(tmp_path):
    program = parse_a7(
        "F :: fn() struct { x: i32 }\n"
        "make :: fn() struct { x: i32 } { ret struct { x: i32 }{ x: 7 } }\n"
    )
    alias, fn_decl = program.declarations
    assert alias.kind == NodeKind.TYPE_ALIAS
    assert alias.value.kind == NodeKind.TYPE_FUNCTION
    assert alias.value.return_type.kind == NodeKind.TYPE_STRUCT
    assert fn_decl.kind == NodeKind.FUNCTION
    assert fn_decl.return_type.kind == NodeKind.TYPE_STRUCT
    assert fn_decl.body.kind == NodeKind.BLOCK

    expect_ok(
        "F :: fn() struct { x: i32 }\n"
        "make :: fn() struct { x: i32 } { ret struct { x: i32 }{ x: 7 } }\n"
        "main :: fn() {\n"
        "    cb: F = make\n"
        "    v := cb()\n"
        "    out := v.x\n"
        "}\n",
        tmp_path,
    )


def test_where_clause_and_inline_type_participate_in_equality_walkers_and_json(tmp_path):
    ast_num = parse_a7("f :: fn(x: $T) $T where T: Numeric { ret x }\n")
    ast_int = parse_a7("f :: fn(x: $T) $T where T: Integer { ret x }\n")
    assert ast_num != ast_int

    inline_x = parse_a7("main :: fn() { v := struct { x: i32 }{ 1 } }\n")
    inline_y = parse_a7("main :: fn() { v := struct { y: i32 }{ 1 } }\n")
    assert inline_x != inline_y

    fn_children = dict((field, child) for field, _, child in iter_children(ast_num.declarations[0]))
    assert "where_clause" in fn_children
    init_node = inline_x.declarations[0].body.statements[0].value
    init_children = {field for field, _, _ in iter_children(init_node)}
    assert "inline_type" in init_children

    src = tmp_path / "ast_fields.a7"
    src.write_text(
        "f :: fn(x: $T) $T where T: Numeric { ret x }\n"
        "main :: fn() { v := struct { x: i32 }{ 1 } }\n",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [sys.executable, str(ROOT / "main.py"), "--mode", "ast", "--format", "json", str(src)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == ExitCode.SUCCESS, proc.stdout + proc.stderr
    ast_json = json.loads(proc.stdout)["stages"]["parse"]["ast"]
    assert "where_clause" in ast_json["declarations"][0]
    init_json = ast_json["declarations"][1]["body"]["statements"][0]["value"]
    assert "inline_type" in init_json


def test_topological_sort_returns_dependencies_before_dependents(tmp_path):
    (tmp_path / "dep_b.a7").write_text("B :: 2\n", encoding="utf-8")
    (tmp_path / "dep_a.a7").write_text('b :: import "dep_b"\nA :: b.B\n', encoding="utf-8")
    (tmp_path / "dep_main.a7").write_text('a :: import "dep_a"\nmain :: fn() {}\n', encoding="utf-8")

    resolver = ModuleResolver([str(tmp_path)])
    resolver.load_module("dep_main")
    order = resolver.topological_sort()
    assert order.index("dep_b") < order.index("dep_a") < order.index("dep_main")


def test_generic_type_alias_declarations_parse():
    program = parse_a7(
        "Arr($T) :: [3]$T\n"
        "Ptr($T) :: ref $T\n"
        "Cb($T) :: fn($T) bool\n"
    )
    arr_decl, ptr_decl, cb_decl = program.declarations
    assert arr_decl.kind == NodeKind.TYPE_ALIAS
    assert [p.name for p in arr_decl.generic_params] == ["T"]
    assert arr_decl.value.kind == NodeKind.TYPE_ARRAY

    assert ptr_decl.kind == NodeKind.TYPE_ALIAS
    assert ptr_decl.value.kind == NodeKind.TYPE_POINTER

    assert cb_decl.kind == NodeKind.TYPE_ALIAS
    assert cb_decl.value.kind == NodeKind.TYPE_FUNCTION


def test_preprocessor_collects_pattern_identifiers_and_enum_types():
    program = parse_a7(
        "Color :: enum { Red, Blue }\n"
        "f :: fn(x: i32, c: i32, unused: i32) i32 {\n"
        "    match x {\n"
        "        case c: ret 1\n"
        "        else: ret 0\n"
        "    }\n"
        "}\n"
    )
    ASTPreprocessor().process(program)
    fn_node = program.declarations[1]
    params = {p.name: p for p in fn_node.parameters}
    assert params["c"].is_used is True
    assert params["unused"].is_used is False

    # Capture patterns must not mark an unrelated outer variable as used.
    capture_prog = parse_a7(
        "g :: fn(v: i32) {\n"
        "    match 1 {\n"
        "        case v: {}\n"
        "        else: {}\n"
        "    }\n"
        "}\n"
    )
    capture_pat = capture_prog.declarations[0].body.statements[0].cases[0].patterns[0]
    capture_pat.is_capture_pattern = True
    ASTPreprocessor().process(capture_prog)
    assert capture_prog.declarations[0].parameters[0].is_used is False

    enum_prog = parse_a7(
        "h :: fn() {\n"
        "    match 1 {\n"
        "        case mod.Color.Red: {}\n"
        "        else: {}\n"
        "    }\n"
        "}\n"
    )
    used = ASTPreprocessor()._collect_used_identifiers(enum_prog.declarations[0].body)
    assert "mod.Color" in used
    assert "mod" in used


def test_speculative_generic_struct_rollback_preserves_dotted_call():
    expr = Parser(Tokenizer("a.b(1 + 2){ 1 }").tokenize()).parse_expression()
    assert expr.kind == NodeKind.CALL
    assert expr.function.kind == NodeKind.FIELD_ACCESS
    assert expr.function.object.kind == NodeKind.IDENTIFIER
    assert expr.function.object.name == "a"
    assert expr.function.field == "b"


def test_error_context_shows_eof_past_trailing_newline_and_clamps_zero_col():
    formatter = ErrorFormatter(Console(file=StringIO(), color_system=None))
    lines = ["main :: fn() {"]
    eof_span = SourceSpan(start_line=2, start_column=1, end_line=2, end_column=2, length=1)
    eof_ctx = formatter._build_source_context(lines, eof_span, context_lines=2).plain
    assert "   2 ┃ " in eof_ctx
    assert "▲" in eof_ctx

    zero_col_span = SourceSpan(start_line=1, start_column=0, end_line=1, end_column=0, length=0)
    zero_ctx = formatter._build_source_context(["abc"], zero_col_span, context_lines=1).plain
    assert "   1 ┃ abc\n" in zero_ctx
    assert "     ┃ ▲\n" in zero_ctx


def test_console_formatter_renders_negative_range_patterns_and_indexed_targets():
    program = parse_a7(
        "main :: fn() {\n"
        "    arr: [2]i32 = [1, 2]\n"
        "    arr[0] = 9\n"
        "    match arr[0] {\n"
        "        case -10..-1: {}\n"
        "        else: {}\n"
        "    }\n"
        "}\n"
    )
    stmts = program.declarations[0].body.statements
    fmt = ConsoleFormatter()
    assign_label = fmt.format_statement_label(stmts[1])
    case_label = fmt.format_statement_label(stmts[2].cases[0])
    assert "arr[0]" in assign_label
    assert "?" not in assign_label
    assert "-10..-1" in case_label
    assert "?" not in case_label


def test_lexer_length_limits_and_number_dot_boundary():
    too_long = "a" * MAX_IDENTIFIER_LENGTH
    with pytest.raises(TokenizerError) as builtin_err:
        Tokenizer(f"@{too_long}").tokenize()
    assert builtin_err.value.error_type == TokenizerErrorType.TOO_LONG_IDENTIFIER

    with pytest.raises(TokenizerError) as generic_err:
        Tokenizer(f"${too_long}").tokenize()
    assert generic_err.value.error_type == TokenizerErrorType.TOO_LONG_IDENTIFIER

    # SPEC 2.5 keeps @123 valid as a BUILTIN_ID token.
    tokens = Tokenizer("@123").tokenize()
    assert tokens[0].type == TokenType.BUILTIN_ID
    assert tokens[0].value == "@123"

    for bad in ("0x1.foo", "0b1.foo", "0o1.foo", "1e2.foo"):
        with pytest.raises(TokenizerError) as num_err:
            Tokenizer(bad).tokenize()
        assert num_err.value.error_type == TokenizerErrorType.INVALID_NUMBER

    range_tokens = Tokenizer("0x1..0x5").tokenize()
    assert [t.type for t in range_tokens[:3]] == [
        TokenType.INTEGER_LITERAL,
        TokenType.DOT_DOT,
        TokenType.INTEGER_LITERAL,
    ]
