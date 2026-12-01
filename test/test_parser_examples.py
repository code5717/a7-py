"""Test parser against all A7 example files on disk."""

from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import pytest

from a7.ast_nodes import ASTNode, NodeKind
from a7.formatters.ast_walk import iter_children
from a7.parser import parse_a7

EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples"

DeclSpec = List[Tuple[NodeKind, Optional[str]]]
ExampleSpec = Tuple[DeclSpec, Set[NodeKind]]

# Expected top-level declarations and required AST node kinds for every
# standalone example in examples/*.a7.
EXAMPLE_SPECS: Dict[str, ExampleSpec] = {
    "000_empty.a7": (
        [(NodeKind.FUNCTION, "main")],
        {NodeKind.PROGRAM, NodeKind.FUNCTION, NodeKind.BLOCK},
    ),
    "001_hello.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.IMPORT, NodeKind.CALL, NodeKind.FIELD_ACCESS, NodeKind.LITERAL},
    ),
    "002_var.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.VAR, NodeKind.CONST, NodeKind.ASSIGNMENT, NodeKind.TYPE_PRIMITIVE},
    ),
    "003_comments.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.IMPORT, NodeKind.VAR, NodeKind.CALL},
    ),
    "004_func.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.FUNCTION, "add"),
            (NodeKind.FUNCTION, "greet"),
            (NodeKind.FUNCTION, "divide"),
            (NodeKind.FUNCTION, "factorial"),
            (NodeKind.FUNCTION, "max"),
            (NodeKind.FUNCTION, "main"),
        ],
        {
            NodeKind.PARAMETER,
            NodeKind.RETURN,
            NodeKind.IF_STMT,
            NodeKind.FOR,
            NodeKind.TYPE_STRUCT,
            NodeKind.STRUCT_INIT,
            NodeKind.FIELD_INIT,
        },
    ),
    "005_for_loop.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {
            NodeKind.FOR,
            NodeKind.FOR_IN,
            NodeKind.FOR_IN_INDEXED,
            NodeKind.BREAK,
            NodeKind.CONTINUE,
            NodeKind.INDEX,
            NodeKind.TYPE_ARRAY,
        },
    ),
    "006_if.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.IF_STMT, NodeKind.IF_EXPR, NodeKind.BINARY, NodeKind.UNARY},
    ),
    "007_while.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.WHILE, NodeKind.IF_STMT, NodeKind.BREAK, NodeKind.CONTINUE, NodeKind.ASSIGNMENT},
    ),
    "008_switch.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.MATCH, NodeKind.CASE_BRANCH, NodeKind.PATTERN_LITERAL},
    ),
    "009_struct.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.STRUCT, "Person"),
            (NodeKind.STRUCT, "Employee"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.STRUCT, NodeKind.FIELD, NodeKind.STRUCT_INIT, NodeKind.FIELD_INIT, NodeKind.TYPE_IDENTIFIER},
    ),
    "010_enum.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.ENUM, "Color"), (NodeKind.FUNCTION, "main")],
        {NodeKind.ENUM, NodeKind.ENUM_VARIANT, NodeKind.MATCH, NodeKind.PATTERN_ENUM},
    ),
    "011_memory.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.STRUCT, "Box"), (NodeKind.FUNCTION, "main")],
        {NodeKind.NEW_EXPR, NodeKind.DEL, NodeKind.DEFER, NodeKind.RETURN},
    ),
    "012_arrays.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.TYPE_ARRAY, NodeKind.ARRAY_INIT, NodeKind.FOR_IN_INDEXED, NodeKind.ASSIGNMENT},
    ),
    "013_pointers.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "increment"), (NodeKind.FUNCTION, "main")],
        {NodeKind.PARAMETER, NodeKind.TYPE_POINTER, NodeKind.ASSIGNMENT},
    ),
    "014_generics.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.FUNCTION, "identity"),
            (NodeKind.STRUCT, "Box"),
            (NodeKind.STRUCT, "Pair"),
            (NodeKind.FUNCTION, "larger"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.GENERIC_PARAM, NodeKind.TYPE_GENERIC, NodeKind.STRUCT_INIT, NodeKind.IF_EXPR},
    ),
    "015_types.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.VAR, NodeKind.TYPE_PRIMITIVE, NodeKind.LITERAL, NodeKind.CALL},
    ),
    "016_unions.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.UNION, "Value"),
            (NodeKind.UNION, "Payload"),
            (NodeKind.FUNCTION, "show_payload"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.UNION, NodeKind.FIELD, NodeKind.MATCH, NodeKind.PATTERN_ENUM, NodeKind.STRUCT_INIT},
    ),
    "017_methods.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.STRUCT, "Counter"),
            (NodeKind.FUNCTION, "increment"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.STRUCT, NodeKind.PARAMETER, NodeKind.TYPE_POINTER, NodeKind.FIELD_ACCESS},
    ),
    "018_modules.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.IMPORT, None),
            (NodeKind.IMPORT, None),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.IMPORT, NodeKind.STRUCT_INIT, NodeKind.TYPE_IDENTIFIER, NodeKind.CALL},
    ),
    "019_literals.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.VAR, NodeKind.LITERAL, NodeKind.TYPE_POINTER, NodeKind.TYPE_PRIMITIVE},
    ),
    "020_operators.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.VAR, NodeKind.BINARY, NodeKind.LITERAL, NodeKind.CALL},
    ),
    "021_control_flow.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.WHILE, NodeKind.FOR, NodeKind.IF_STMT, NodeKind.CONTINUE},
    ),
    "022_function_pointers.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.TYPE_ALIAS, "BinaryOp"),
            (NodeKind.TYPE_ALIAS, "UnaryOp"),
            (NodeKind.FUNCTION, "add"),
            (NodeKind.FUNCTION, "sub"),
            (NodeKind.FUNCTION, "double"),
            (NodeKind.FUNCTION, "apply_binary"),
            (NodeKind.FUNCTION, "apply_unary"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.TYPE_ALIAS, NodeKind.TYPE_FUNCTION, NodeKind.RETURN},
    ),
    "023_inline_structs.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "make_point"), (NodeKind.FUNCTION, "main")],
        {NodeKind.TYPE_STRUCT, NodeKind.STRUCT_INIT, NodeKind.FIELD, NodeKind.RETURN},
    ),
    "024_defer.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.DEFER, NodeKind.CALL},
    ),
    "025_linked_list.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.STRUCT, "Node"), (NodeKind.FUNCTION, "main")],
        {NodeKind.STRUCT, NodeKind.WHILE, NodeKind.MATCH_EXPR, NodeKind.PATTERN_LITERAL},
    ),
    "026_binary_tree.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.STRUCT, "Node"),
            (NodeKind.FUNCTION, "node_value"),
            (NodeKind.FUNCTION, "node_left"),
            (NodeKind.FUNCTION, "node_right"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.TYPE_ARRAY, NodeKind.ARRAY_INIT, NodeKind.CAST, NodeKind.INDEX, NodeKind.WHILE, NodeKind.MATCH_EXPR},
    ),
    "027_callbacks.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.TYPE_ALIAS, "Handler"),
            (NodeKind.FUNCTION, "on_click"),
            (NodeKind.FUNCTION, "on_submit"),
            (NodeKind.FUNCTION, "on_cancel"),
            (NodeKind.FUNCTION, "dispatch"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.TYPE_ALIAS, NodeKind.TYPE_FUNCTION, NodeKind.PARAMETER, NodeKind.CALL},
    ),
    "028_state_machine.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.ENUM, "State"),
            (NodeKind.FUNCTION, "transition"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.ENUM, NodeKind.ENUM_VARIANT, NodeKind.MATCH, NodeKind.PATTERN_ENUM, NodeKind.RETURN},
    ),
    "029_sorting.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.TYPE_ALIAS, "Comparator"),
            (NodeKind.FUNCTION, "ascending"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.TYPE_ALIAS, NodeKind.TYPE_FUNCTION, NodeKind.FOR, NodeKind.FOR_IN_INDEXED, NodeKind.INDEX, NodeKind.CAST},
    ),
    "030_calculator.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.IMPORT, None),
            (NodeKind.FUNCTION, "add"),
            (NodeKind.FUNCTION, "subtract"),
            (NodeKind.FUNCTION, "multiply"),
            (NodeKind.FUNCTION, "divide"),
            (NodeKind.FUNCTION, "power"),
            (NodeKind.FUNCTION, "percentage"),
            (NodeKind.FUNCTION, "sqrt"),
            (NodeKind.FUNCTION, "abs"),
            (NodeKind.FUNCTION, "round_nearest"),
            (NodeKind.FUNCTION, "round3"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.FOR, NodeKind.IF_EXPR, NodeKind.IF_STMT, NodeKind.RETURN},
    ),
    "031_number_guessing.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.ARRAY_INIT, NodeKind.FOR_IN_INDEXED, NodeKind.IF_STMT, NodeKind.BREAK},
    ),
    "032_prime_numbers.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.FUNCTION, "is_prime"),
            (NodeKind.FUNCTION, "gcd"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.FOR, NodeKind.WHILE, NodeKind.BREAK, NodeKind.RETURN},
    ),
    "033_fibonacci.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "fib"), (NodeKind.FUNCTION, "main")],
        {NodeKind.WHILE, NodeKind.CAST, NodeKind.IF_STMT, NodeKind.RETURN},
    ),
    "034_string_utils.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.FUNCTION, "length"),
            (NodeKind.FUNCTION, "contains"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.FOR_IN, NodeKind.SLICE, NodeKind.IF_STMT, NodeKind.RETURN},
    ),
    "035_matrix.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.TYPE_ARRAY, NodeKind.ARRAY_INIT, NodeKind.BINARY, NodeKind.ASSIGNMENT},
    ),
    "036_control_flow_edges.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.MATCH, NodeKind.DEFER, NodeKind.FOR_IN, NodeKind.SLICE, NodeKind.BREAK, NodeKind.CONTINUE},
    ),
    "037_language_tour.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.TYPE_ALIAS, "BinaryOp"),
            (NodeKind.STRUCT, "Point"),
            (NodeKind.ENUM, "Scale"),
            (NodeKind.UNION, "Value"),
            (NodeKind.FUNCTION, "add"),
            (NodeKind.FUNCTION, "area"),
            (NodeKind.FUNCTION, "bump"),
            (NodeKind.STRUCT, "HeapBox"),
            (NodeKind.FUNCTION, "apply"),
            (NodeKind.FUNCTION, "main"),
        ],
        {
            NodeKind.TYPE_ALIAS,
            NodeKind.STRUCT,
            NodeKind.ENUM,
            NodeKind.UNION,
            NodeKind.MATCH,
            NodeKind.NEW_EXPR,
            NodeKind.DEL,
            NodeKind.DEFER,
            NodeKind.SLICE,
            NodeKind.FOR_IN,
            NodeKind.FOR_IN_INDEXED,
            NodeKind.WHILE,
        },
    ),
    "038_inventory_report.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.STRUCT, "Item"),
            (NodeKind.FUNCTION, "value_of"),
            (NodeKind.FUNCTION, "apply_discount"),
            (NodeKind.FUNCTION, "print_item"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.STRUCT, NodeKind.TYPE_POINTER, NodeKind.STRUCT_INIT, NodeKind.RETURN},
    ),
    "039_text_analyzer.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.FUNCTION, "is_vowel"),
            (NodeKind.FUNCTION, "count_vowels"),
            (NodeKind.FUNCTION, "count_char"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.FOR_IN, NodeKind.SLICE, NodeKind.IF_STMT, NodeKind.RETURN},
    ),
    "040_task_board.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.STRUCT, "Task"),
            (NodeKind.FUNCTION, "complete"),
            (NodeKind.FUNCTION, "raise_priority"),
            (NodeKind.FUNCTION, "risk_score"),
            (NodeKind.FUNCTION, "priority_label"),
            (NodeKind.FUNCTION, "print_task"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.STRUCT, NodeKind.TYPE_POINTER, NodeKind.MATCH, NodeKind.PATTERN_LITERAL},
    ),
    "041_route_simulation.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.STRUCT, "Point"),
            (NodeKind.FUNCTION, "abs_i32"),
            (NodeKind.FUNCTION, "move_by"),
            (NodeKind.FUNCTION, "manhattan"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.STRUCT, NodeKind.TYPE_ARRAY, NodeKind.FOR, NodeKind.INDEX, NodeKind.CAST},
    ),
    "042_gradebook.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.STRUCT, "Student"),
            (NodeKind.FUNCTION, "average"),
            (NodeKind.FUNCTION, "letter"),
            (NodeKind.FUNCTION, "add_curve"),
            (NodeKind.FUNCTION, "print_student"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.STRUCT, NodeKind.MATCH, NodeKind.PATTERN_RANGE, NodeKind.PATTERN_LITERAL, NodeKind.INDEX, NodeKind.CAST},
    ),
    "043_math_library.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.IMPORT, NodeKind.VAR, NodeKind.BINARY, NodeKind.UNARY, NodeKind.CALL},
    ),
    "044_indexing_rules.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.FUNCTION, "main")],
        {NodeKind.TYPE_ARRAY, NodeKind.ARRAY_INIT, NodeKind.WHILE, NodeKind.FOR, NodeKind.FOR_IN, NodeKind.INDEX, NodeKind.CAST},
    ),
    "045_formatting.a7": (
        [(NodeKind.IMPORT, None), (NodeKind.STRUCT, "Point"), (NodeKind.FUNCTION, "main")],
        {NodeKind.STRUCT, NodeKind.STRUCT_INIT, NodeKind.ARRAY_INIT, NodeKind.TYPE_POINTER, NodeKind.UNARY},
    ),
    "046_match_full.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.ENUM, "Grade"),
            (NodeKind.FUNCTION, "describe"),
            (NodeKind.FUNCTION, "bucket"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.ENUM, NodeKind.MATCH, NodeKind.FALL, NodeKind.PATTERN_ENUM, NodeKind.PATTERN_RANGE},
    ),
    "047_safety_obligations.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.FUNCTION, "safe_ratio"),
            (NodeKind.STRUCT, "Scale"),
            (NodeKind.FUNCTION, "unsafe_field_ratio"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.STRUCT, NodeKind.IF_STMT, NodeKind.WHILE, NodeKind.FOR_IN, NodeKind.INDEX, NodeKind.CAST},
    ),
    "048_worklist_traversal.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.STRUCT, "Node"),
            (NodeKind.VAR, "nodes"),
            (NodeKind.FUNCTION, "node_at"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.STRUCT, NodeKind.TYPE_ARRAY, NodeKind.WHILE, NodeKind.FOR_IN, NodeKind.INDEX, NodeKind.CAST},
    ),
    "049_expense_ledger.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.STRUCT, "Entry"),
            (NodeKind.STRUCT, "Ledger"),
            (NodeKind.FUNCTION, "cat_name"),
            (NodeKind.FUNCTION, "post"),
            (NodeKind.FUNCTION, "total"),
            (NodeKind.FUNCTION, "print_ledger"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.STRUCT, NodeKind.TYPE_POINTER, NodeKind.MATCH, NodeKind.PATTERN_LITERAL},
    ),
    "050_tip_split.a7": (
        [
            (NodeKind.IMPORT, None),
            (NodeKind.STRUCT, "Bill"),
            (NodeKind.FUNCTION, "tip_percent"),
            (NodeKind.FUNCTION, "grade"),
            (NodeKind.FUNCTION, "settle"),
            (NodeKind.FUNCTION, "main"),
        ],
        {NodeKind.STRUCT, NodeKind.MATCH, NodeKind.PATTERN_LITERAL, NodeKind.IF_STMT, NodeKind.RETURN},
    ),
}


def _collect_ast_kinds(root: ASTNode) -> Set[NodeKind]:
    """Iteratively validate AST invariants and collect all NodeKinds in the tree."""
    assert isinstance(root, ASTNode)
    assert root.kind == NodeKind.PROGRAM
    assert root.span is not None
    assert root.declarations, "program must contain at least one declaration"

    kinds: Set[NodeKind] = set()
    stack = [root]
    while stack:
        node = stack.pop()
        assert isinstance(node, ASTNode)
        assert isinstance(node.kind, NodeKind)
        assert "ERROR" not in node.kind.name
        assert node.span is not None, f"missing source span on {node.kind.name}"
        assert node.span.start_line >= 1, f"invalid start line on {node.kind.name}"
        kinds.add(node.kind)
        for _, _, child in iter_children(node):
            stack.append(child)
    return kinds


def test_all_example_files_are_covered():
    """Every examples/*.a7 file on disk must have an explicit structural spec."""
    on_disk = sorted(p.name for p in EXAMPLES_DIR.glob("*.a7"))
    assert len(on_disk) == 51
    assert sorted(EXAMPLE_SPECS) == on_disk


@pytest.mark.parametrize("filename", sorted(EXAMPLE_SPECS))
def test_example_parses_with_expected_structure(filename: str):
    """Parse each real example file from disk and verify declarations and AST kinds."""
    source_path = EXAMPLES_DIR / filename
    ast = parse_a7(source_path.read_text(), str(source_path))
    observed_kinds = _collect_ast_kinds(ast)

    expected_decls, required_kinds = EXAMPLE_SPECS[filename]
    actual_decls = [(decl.kind, decl.name) for decl in ast.declarations]
    assert actual_decls == expected_decls

    functions = [decl for decl in ast.declarations if decl.kind == NodeKind.FUNCTION]
    for func in functions:
        assert func.body is not None and func.body.kind == NodeKind.BLOCK
    assert any(func.name == "main" for func in functions)

    missing_kinds = required_kinds - observed_kinds
    assert not missing_kinds, f"{filename} missing expected AST kinds: {missing_kinds}"


class TestExampleASTDetails:
    """Detailed AST checks for representative examples."""

    def test_004_func_signatures(self):
        ast = parse_a7((EXAMPLES_DIR / "004_func.a7").read_text(), "004_func.a7")
        by_name = {d.name: d for d in ast.declarations if d.kind == NodeKind.FUNCTION}
        assert [p.param_type.type_name for p in by_name["add"].parameters] == ["i32", "i32"]
        assert by_name["add"].return_type.type_name == "i32"
        assert by_name["greet"].return_type is None
        assert by_name["divide"].return_type.kind == NodeKind.TYPE_STRUCT
        assert [f.name for f in by_name["divide"].return_type.fields] == ["quotient", "remainder"]

    def test_015_types_variable_annotations(self):
        ast = parse_a7((EXAMPLES_DIR / "015_types.a7").read_text(), "015_types.a7")
        main_fn = next(d for d in ast.declarations if d.kind == NodeKind.FUNCTION and d.name == "main")
        typed_vars = [s for s in main_fn.body.statements if s.kind == NodeKind.VAR]
        assert [(v.name, v.explicit_type.type_name) for v in typed_vars] == [
            ("i", "i32"),
            ("f", "f64"),
            ("b", "bool"),
            ("c", "char"),
            ("s", "string"),
        ]

    def test_034_string_utils_length_loop(self):
        ast = parse_a7((EXAMPLES_DIR / "034_string_utils.a7").read_text(), "034_string_utils.a7")
        length_fn = next(d for d in ast.declarations if d.kind == NodeKind.FUNCTION and d.name == "length")
        assert [p.param_type.type_name for p in length_fn.parameters] == ["string"]
        assert length_fn.return_type.type_name == "usize"
        for_in = next(s for s in length_fn.body.statements if s.kind == NodeKind.FOR_IN)
        assert not any(s.kind == NodeKind.IF_STMT for s in for_in.body.statements)

    def test_048_worklist_traversal_queue_structure(self):
        ast = parse_a7((EXAMPLES_DIR / "048_worklist_traversal.a7").read_text(), "048_worklist_traversal.a7")
        node_struct = next(d for d in ast.declarations if d.kind == NodeKind.STRUCT and d.name == "Node")
        assert [f.name for f in node_struct.fields] == ["value", "left", "right", "depth"]
        main_fn = next(d for d in ast.declarations if d.kind == NodeKind.FUNCTION and d.name == "main")
        var_names = [s.name for s in main_fn.body.statements if s.kind == NodeKind.VAR]
        assert {"queue", "head", "tail", "visited", "total", "depth_sum", "breadth"} <= set(var_names)
        assert any(s.kind == NodeKind.WHILE for s in main_fn.body.statements)
        assert any(s.kind == NodeKind.FOR_IN for s in main_fn.body.statements)
