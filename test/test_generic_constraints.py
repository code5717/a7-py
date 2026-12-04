"""Generic constraints are resolved or rejected, never dropped (P2-3, P2-7).

A constraint that named no type set used to vanish, so `$T: Bogus` and
`$T: Signed` accepted every type. SPEC 7.3 lists the predefined sets
Numeric, Integer, Float, Signed and Unsigned; a `Name :: @type_set(...)`
alias in the file wins over a predefined set of the same name.
"""

from __future__ import annotations

import pytest

from conftest import expect_exit, expect_ok, run_both_profiles


def test_predefined_sets_and_a_shadowing_alias_run(tmp_path, zig):
    source = """\
io :: import "std/io"

Numeric :: @type_set(i8, i16)

twice($T: Numeric) :: fn(x: $T) $T { ret x + x }
neg($T: Signed) :: fn(x: $T) $T { ret -x }
low($T: Unsigned) :: fn(x: $T) $T { ret x & 15 }
larger :: fn(a: $T, b: $T) $T where T: Integer {
    ret if a > b { a } else { b }
}

main :: fn() {
    small: i8 = 21
    f: f64 = 2.5
    u: u16 = 300
    a: i32 = 3
    b: i32 = 9
    io.println("{} {} {} {} {}", twice(small), neg(a), neg(f), low(u), larger(a, b))
}
"""
    assert run_both_profiles(source, tmp_path, zig) == "42 -3 -2.5 12 9\n"


@pytest.mark.parametrize(
    ("declaration", "call", "fragment"),
    [
        pytest.param(
            "f($T: Bogus) :: fn(x: $T) $T { ret x }", 'f("s")',
            "Constraint of '$T': 'Bogus' is not a type set",
            id="unknown-constraint-name",
        ),
        pytest.param(
            "f($T: SignedInt) :: fn(x: $T) $T { ret x }", "f(1)",
            "'SignedInt' is not a type set",
            id="name-the-spec-does-not-list",
        ),
        pytest.param(
            "f($T: @type_set(i32, Missing)) :: fn(x: $T) $T { ret x }", "f(1)",
            "@type_set member 'Missing' is not a known type",
            id="unresolved-member",
        ),
        pytest.param(
            "f($T: Signed) :: fn(x: $T) $T { ret x }", "f(u)",
            "Generic parameter '$T' requires Signed, got u8",
            id="signed-excludes-unsigned",
        ),
        pytest.param(
            "f($T: Unsigned) :: fn(x: $T) $T { ret x }", "f(1.5)",
            "Generic parameter '$T' requires Unsigned, got f64",
            id="unsigned-excludes-float",
        ),
        pytest.param(
            "Numeric :: @type_set(i8)\nf($T: Numeric) :: fn(x: $T) $T { ret x }", "f(1.5)",
            "Generic parameter '$T' requires @type_set(i8), got f64",
            id="alias-shadows-predefined-set",
        ),
        pytest.param(
            "V :: struct { x: i32 }\nf($T: @type_set(i32, V)) :: fn(x: $T) { }", 'f("s")',
            "Generic parameter '$T' requires @type_set(V, i32), got string",
            id="struct-member-still-constrains",
        ),
    ],
)
def test_constraints_that_do_not_hold_are_rejected(tmp_path, declaration, call, fragment):
    source = f"{declaration}\n\nmain :: fn() {{\n    u: u8 = 1\n    r := {call}\n}}\n"
    if "fn(x: $T) { }" in declaration:
        source = source.replace(f"r := {call}", call)
    result = expect_exit(source, tmp_path, 6, fragment)
    assert len(result.failure.details) == 1, result.failure.details


def test_cast_of_an_integer_constrained_parameter_runs(tmp_path, zig):
    source = """\
io :: import "std/io"

to_f64($T: Integer) :: fn(x: $T) f64 {
    ret cast(f64, x)
}

widen($T: @type_set(i8, i16, i32)) :: fn(x: $T) i64 {
    ret cast(i64, x)
}

same($T: Float) :: fn(x: $T) f64 {
    ret cast(f64, x)
}

main :: fn() {
    a: i32 = 4
    b: f32 = 1.5
    c: i16 = 7
    u: u8 = 200
    io.println("{} {} {} {}", to_f64(a), to_f64(u), widen(c), same(b))
}
"""
    assert run_both_profiles(source, tmp_path, zig) == "4 200 7 1.5\n"


@pytest.mark.parametrize(
    ("function", "fragment"),
    [
        pytest.param(
            "conv :: fn(x: $T) i64 { ret cast(i64, x) }",
            "'$T' has no constraint, so it may be any type; declare it as '$T: Numeric'",
            id="unconstrained-source",
        ),
        pytest.param(
            "conv($T: Numeric) :: fn(x: $T) i64 { ret cast(i64, x) }",
            "the constraint admits",
            id="some-admitted-type-does-not-fit",
        ),
        pytest.param(
            "conv($T: Numeric) :: fn(x: $T) f64 { ret cast(f64, x) }",
            "admits float types, and one cast site converts either integers or floats",
            id="integers-and-floats-in-one-cast",
        ),
    ],
)
def test_cast_of_a_parameter_that_may_not_convert_is_rejected(tmp_path, function, fragment):
    result = expect_exit(f"{function}\n\nmain :: fn() {{\n}}\n", tmp_path, 6, fragment)
    assert len(result.failure.details) == 1, result.failure.details


@pytest.mark.parametrize(
    ("function", "fragment"),
    [
        pytest.param(
            "conv($A: @type_set(i8, i16), $B: @type_set(i32, f64)) :: fn(x: $A, _b: $B) $B { ret cast($B, x) }",
            "admits float types, and one cast site converts either integers or floats",
            id="int-source-mixed-target",
        ),
        pytest.param(
            "conv($A: @type_set(i8, f32), $B: @type_set(i32, i64)) :: fn(x: $A, _b: $B) $B { ret cast($B, x) }",
            "admits float types, and one cast site converts either integers or floats",
            id="mixed-source-int-target",
        ),
        pytest.param(
            "conv($A: @type_set(i8, f32), $B: @type_set(f32, f64)) :: fn(x: $A, _b: $B) $B { ret cast($B, x) }",
            "admits float types, and one cast site converts either integers or floats",
            id="mixed-source-float-target",
        ),
        pytest.param(
            "conv($B: @type_set(i32, f64)) :: fn(x: i8, _b: $B) $B { ret cast($B, x) }",
            "admits float types, and one cast site converts either integers or floats",
            id="concrete-int-source-mixed-target",
        ),
        pytest.param(
            "conv($B: @type_set(i32, f64)) :: fn(x: f32, _b: $B) $B { ret cast($B, x) }",
            "admits float types, and one cast site converts either integers or floats",
            id="concrete-float-source-mixed-target",
        ),
    ],
)
def test_mixed_dual_or_target_generic_casts_are_rejected(tmp_path, function, fragment):
    result = expect_exit(f"{function}\n\nmain :: fn() {{\n}}\n", tmp_path, 6, fragment)
    assert len(result.failure.details) == 1, result.failure.details


def test_dual_generic_cast_classifier_covers_all_four_homogeneous_pairs():
    from a7.cast_classifier import CastClass, CastConversion, classify_cast
    from a7.types import F32, F64, GenericParamType, I8, I16, I32, I64, TypeSet, U16, U32

    int_src = GenericParamType("A", TypeSet(frozenset({I8, I16})))
    int_wide_dst = GenericParamType("B", TypeSet(frozenset({I32, I64})))
    uint_dst = GenericParamType("B", TypeSet(frozenset({U16, U32})))
    float_src = GenericParamType("A", TypeSet(frozenset({F32, F64})))
    float_dst = GenericParamType("B", TypeSet(frozenset({F32, F64})))
    mixed_dst = GenericParamType("B", TypeSet(frozenset({I32, F64})))

    int_to_int_lossless = classify_cast(int_src, int_wide_dst)
    assert int_to_int_lossless.kind is CastClass.LOSSLESS
    assert int_to_int_lossless.conversion is CastConversion.INT_TO_INT

    int_to_int_narrow = classify_cast(int_src, uint_dst, source_nonnegative=True)
    assert int_to_int_narrow.kind is CastClass.PROVABLE_NARROWING
    assert int_to_int_narrow.conversion is CastConversion.INT_TO_INT

    float_to_float = classify_cast(float_src, float_dst)
    assert float_to_float.kind is CastClass.EXPLICIT_NUMERIC
    assert float_to_float.conversion is CastConversion.FLOAT_TO_FLOAT

    int_to_float = classify_cast(int_src, float_dst)
    assert int_to_float.kind is CastClass.EXPLICIT_NUMERIC
    assert int_to_float.conversion is CastConversion.INT_TO_FLOAT

    float_to_int = classify_cast(float_src, int_wide_dst)
    assert float_to_int.kind is CastClass.EXPLICIT_NUMERIC
    assert float_to_int.conversion is CastConversion.FLOAT_TO_INT

    mixed = classify_cast(int_src, mixed_dst)
    assert mixed.kind is CastClass.FORBIDDEN
    assert "admits float types, and one cast site converts either integers or floats" in mixed.reason


def test_dual_generic_cast_zig_lowering_for_all_four_homogeneous_pairs(tmp_path):
    from a7.ast_nodes import ASTNode, NodeKind
    from a7.backends.zig import ZigCodeGenerator
    from a7.cast_classifier import classify_cast
    from a7.proof_discharge import BackendPlan, Obligation, ObligationKind, ProofResult
    from a7.types import F32, F64, GenericParamType, I32, I64, TypeSet

    source = """\
int_to_uint($A: @type_set(i8, i16), $B: @type_set(u16, u32)) :: fn(x: $A, fallback: $B) $B {
    if x >= 0 {
        ret cast($B, x)
    }
    ret fallback
}

int_to_wide($A: @type_set(i8, i16), $B: @type_set(i32, i64)) :: fn(x: $A, _tag: $B) $B {
    ret cast($B, x)
}

float_to_float($A: @type_set(f32, f64), $B: @type_set(f32, f64)) :: fn(x: $A, _tag: $B) $B {
    ret cast($B, x)
}

int_to_float($A: @type_set(i8, i16), $B: @type_set(f32, f64)) :: fn(x: $A, _tag: $B) $B {
    ret cast($B, x)
}

lit_float_to_int($B: @type_set(i32, i64)) :: fn(_tag: $B) $B {
    ret cast($B, 3.0)
}

main :: fn() {
    a: i8 = 7
    b: f64 = 1.5
    u: u16 = 0
    w: i32 = 0
    f: f32 = 0.0
    r1 := int_to_uint(a, u)
    r2 := int_to_wide(a, w)
    r3 := float_to_float(b, f)
    r4 := int_to_float(a, f)
    r5 := lit_float_to_int(w)
}
"""
    result = expect_ok(source, tmp_path)
    zig_code = result.codegen_result["output_code"]
    assert "@as(B, @intCast(x))" in zig_code
    assert "@as(B, x)" in zig_code
    assert "@as(B, @floatCast(x))" in zig_code
    assert "@as(B, @floatFromInt(x))" in zig_code
    assert "@as(B, @intFromFloat(3.0))" in zig_code

    # Dual-generic float-to-int on an unproven runtime variable passes classification
    # as FLOAT_TO_INT and is gated by the safety pass's float-to-int range proof.
    unproven_float_to_int = """\
float_to_int($A: @type_set(f32, f64), $B: @type_set(i32, i64)) :: fn(x: $A, _tag: $B) $B {
    ret cast($B, x)
}

main :: fn() {
}
"""
    expect_exit(unproven_float_to_int, tmp_path, 6, "float-to-int cast requires finite integral range proof")

    # Direct backend lowering check for dual-generic FLOAT_TO_INT ($A: Float -> $B: Int).
    float_src = GenericParamType("A", TypeSet(frozenset({F32, F64})))
    int_dst = GenericParamType("B", TypeSet(frozenset({I32, I64})))
    cast_node = ASTNode(
        kind=NodeKind.CAST,
        target_type=ASTNode(kind=NodeKind.TYPE_GENERIC, name="B"),
        expression=ASTNode(kind=NodeKind.IDENTIFIER, name="x"),
    )
    cast_node.cast_decision = classify_cast(float_src, int_dst)
    cast_node.cast_source_type = float_src
    cast_node.cast_target_type = int_dst
    plan = BackendPlan()
    plan.approve(
        ProofResult(
            proven=True,
            obligation=Obligation(
                kind=ObligationKind.CAST,
                node_id=id(cast_node),
                backend_operation="cast",
                span=None,
                operand_type=float_src,
                required_proof="cast must be classified and range-proven",
                diagnostic_code=None,
            ),
            reason="proven",
        )
    )
    gen = ZigCodeGenerator()
    gen._backend_plan = plan
    gen._generic_env = {"A", "B"}
    assert gen._emit_cast(cast_node) == "@as(B, @intFromFloat(x))"
