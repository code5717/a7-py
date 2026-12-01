"""Regression tests for audit safety fixes and modulo bounds proofs."""

import pytest

from conftest import compile_program, expect_exit, expect_ok, failure_text


IO = 'io :: import "std/io"\n'
BOX = "Box :: struct { value: i32 }\n"
OUTER = "Outer :: struct { ptr: ref Box }\n"
OPTION = "Maybe($T) :: union(tag) { some: $T, none: bool }\n"


# ---------------------------------------------------------------------------
# Critical #1: Joined-allocation alias nil-write invalidates overlapping paths
# ---------------------------------------------------------------------------


def test_joined_allocation_alias_nil_write_invalidates_fresh_field(tmp_path):
    source = BOX + OUTER + """
run :: fn(flag: bool) {
    o1 := new Outer
    if o1 == nil { ret }
    o2 := new Outer
    if o2 == nil { del o1; ret }
    a := o1
    if !flag { a = o2 }
    b := a
    if a.ptr == nil { del o1; del o2; ret }
    b.ptr = nil
    x := a.ptr.value
    del o1
    del o2
}
main :: fn() { run(true) }
"""
    expect_exit(source, tmp_path, 6, "Reference not proven non-nil")


def test_joined_allocation_alias_nil_write_invalidates_assigned_field(tmp_path):
    source = BOX + OUTER + """
run :: fn(flag: bool) {
    p1 := new Box
    if p1 == nil { ret }
    p2 := new Box
    if p2 == nil { del p1; ret }
    o1 := new Outer
    if o1 == nil { del p1; del p2; ret }
    o2 := new Outer
    if o2 == nil { del o1; del p1; del p2; ret }
    o1.ptr = p1
    o2.ptr = p2
    a := o1
    if !flag { a = o2 }
    b := a
    if a.ptr == nil { del o1; del o2; del p1; del p2; ret }
    b.ptr = nil
    x := a.ptr.value
    del o1
    del o2
    del p1
    del p2
}
main :: fn() { run(true) }
"""
    expect_exit(source, tmp_path, 6, "Reference not proven non-nil")


def test_single_holder_nil_write_invalidates_fresh_selected_field(tmp_path):
    source = BOX + OUTER + """
run :: fn(flag: bool) {
    o1 := new Outer
    if o1 == nil { ret }
    o2 := new Outer
    if o2 == nil { del o1; ret }
    selected := o1
    if flag { selected = o2 }
    if selected.ptr != nil {
        o1.ptr = nil
        x := selected.ptr.value
    }
    del o1
    del o2
}
main :: fn() { run(false) }
"""
    expect_exit(source, tmp_path, 6, "Reference not proven non-nil")


def test_legacy_callee_write_on_joined_holder_invalidates_alias(tmp_path):
    source = BOX + OUTER + """
clear :: fn(h: ref Outer) {
    while false {}
    h.ptr = nil
}
run :: fn(flag: bool) {
    o1 := new Outer
    if o1 == nil { ret }
    o2 := new Outer
    if o2 == nil { del o1; ret }
    a := o1
    if !flag { a = o2 }
    b := a
    if a.ptr == nil { del o1; del o2; ret }
    clear(b)
    x := a.ptr.value
    del o1
    del o2
}
main :: fn() { run(true) }
"""
    expect_exit(source, tmp_path, 6, "Reference not proven non-nil")


def test_disjoint_holder_nil_write_preserves_other_holder_non_nil(tmp_path):
    source = BOX + OUTER + """
run :: fn() {
    p1 := new Box
    if p1 == nil { ret }
    o1 := new Outer
    if o1 == nil { del p1; ret }
    o2 := new Outer
    if o2 == nil { del o1; del p1; ret }
    o1.ptr = p1
    if o1.ptr != nil {
        o2.ptr = nil
        x := o1.ptr.value
    }
    del o1
    del o2
    del p1
}
main :: fn() { run() }
"""
    expect_ok(source, tmp_path)


# ---------------------------------------------------------------------------
# Critical #2: Joined-allocation `del` through selected field alias
# ---------------------------------------------------------------------------


def test_joined_allocation_del_through_selected_field_alias_rejects_uaf(tmp_path):
    source = BOX + OUTER + """
run :: fn(flag: bool) {
    a: ref Outer = nil
    if flag { a = new Outer } else { a = new Outer }
    if a == nil { ret }
    b := a
    if a.ptr == nil { del a; ret }
    del b.ptr
    x := a.ptr.value
    del a
}
main :: fn() { run(true) }
"""
    expect_exit(source, tmp_path, 6, "Use after move or delete")


def test_joined_allocation_del_through_alias_rejects_candidate_read(tmp_path):
    source = BOX + OUTER + """
run :: fn(flag: bool) {
    o1 := new Outer
    if o1 == nil { ret }
    o2 := new Outer
    if o2 == nil { del o1; ret }
    a := o1
    if !flag { a = o2 }
    b := a
    if b.ptr == nil { del o1; del o2; ret }
    del b.ptr
    if o1.ptr != nil {
        x := o1.ptr.value
    }
    del o1
    del o2
}
main :: fn() { run(true) }
"""
    expect_exit(source, tmp_path, 6, "Use after move or delete")


def test_joined_allocation_del_through_alias_rejects_double_delete(tmp_path):
    source = BOX + OUTER + """
run :: fn(flag: bool) {
    o1 := new Outer
    if o1 == nil { ret }
    o2 := new Outer
    if o2 == nil { del o1; ret }
    a := o1
    if !flag { a = o2 }
    b := a
    if a.ptr == nil { del o1; del o2; ret }
    del b.ptr
    del a.ptr
    del o1
    del o2
}
main :: fn() { run(true) }
"""
    expect_exit(source, tmp_path, 6, "Use after move or delete")


def test_disjoint_holder_del_field_preserves_other_holder_field(tmp_path):
    source = BOX + OUTER + """
run :: fn() {
    p1 := new Box
    if p1 == nil { ret }
    p2 := new Box
    if p2 == nil { del p1; ret }
    o1 := new Outer
    if o1 == nil { del p1; del p2; ret }
    o2 := new Outer
    if o2 == nil { del o1; del p1; del p2; ret }
    o1.ptr = p1
    o2.ptr = p2
    del o1.ptr
    if o2.ptr != nil {
        x := o2.ptr.value
        del o2.ptr
    }
    del o1
    del o2
}
main :: fn() { run() }
"""
    expect_ok(source, tmp_path)


def test_complementary_selected_holders_keep_replacement_and_del_distinct(tmp_path):
    source = BOX + """
Holder :: struct { child: ref Box }
trial :: fn(flag: bool) {
    x := new Box; if x == nil { ret }
    y := new Box; if y == nil { del x; ret }
    z := new Box; if z == nil { del x; del y; ret }
    a := new Holder; if a == nil { del x; del y; del z; ret }
    b := new Holder; if b == nil { del a; del x; del y; del z; ret }
    x.value = 11; y.value = 22; z.value = 33
    a.child = x; b.child = y
    p := a; q := b
    if flag { p = b; q = a }
    if p.child != nil { del p.child }
    p.child = z
    if p.child != nil { v1 := p.child.value }
    if q.child != nil { v2 := q.child.value; del q.child }
    del z; del a; del b
}
main :: fn() { trial(false); trial(true) }
"""
    expect_ok(source, tmp_path)


# ---------------------------------------------------------------------------
# Critical #3: Stack/static lvalue passed via implicit_ref_args to deleting fn
# ---------------------------------------------------------------------------


def test_implicit_ref_arg_to_direct_deleting_callee_is_rejected(tmp_path):
    source = """
bad_free :: fn(x: ref i32) { del x }
main :: fn() {
    v: i32 = 10
    bad_free(v)
}
"""
    expect_exit(source, tmp_path, 6, "implicitly borrowed non-heap value")


def test_implicit_ref_arg_to_transitive_deleting_callee_is_rejected(tmp_path):
    source = """
bad_free :: fn(x: ref i32) { del x }
wrapper :: fn(x: ref i32) { bad_free(x) }
main :: fn() {
    v: i32 = 10
    wrapper(v)
}
"""
    expect_exit(source, tmp_path, 6, "implicitly borrowed non-heap value")


def test_implicit_ref_arg_to_function_pointer_callee_is_rejected(tmp_path):
    source = """
bad_free :: fn(x: ref i32) { del x }
main :: fn() {
    cb: fn(ref i32) = bad_free
    v: i32 = 10
    cb(v)
}
"""
    expect_exit(source, tmp_path, 6, "implicitly borrowed non-heap value")


def test_implicit_ref_arg_forwarded_to_callback_is_rejected(tmp_path):
    source = """
bad_free :: fn(x: ref i32) { del x }
apply :: fn(cb: fn(ref i32), x: ref i32) { cb(x) }
main :: fn() {
    v: i32 = 10
    apply(bad_free, v)
}
"""
    expect_exit(source, tmp_path, 6, "implicitly borrowed non-heap value")


def test_implicit_ref_arg_to_mutating_or_field_deleting_callee_stays_valid(tmp_path):
    source = BOX + OUTER + """
inc :: fn(x: ref i32) { x += 1 }
clear_field :: fn(h: ref Outer) {
    if h.ptr != nil { del h.ptr }
}
other_free :: fn(a: ref Box, b: ref Box) { del a }
main :: fn() {
    v: i32 = 10
    inc(v)
    p := new Box
    if p == nil { ret }
    h := Outer{ptr: p}
    clear_field(h)
    q := new Box
    if q == nil { ret }
    b := Box{value: 5}
    other_free(q, b)
}
"""
    expect_ok(source, tmp_path)


# ---------------------------------------------------------------------------
# Critical #4: REF_NON_NIL proof on MATCH and MATCH_EXPR over ref Union
# ---------------------------------------------------------------------------


def test_match_stmt_over_nil_ref_union_is_rejected(tmp_path):
    source = OPTION + """
main :: fn() {
    p: ref Maybe(i32) = nil
    match p {
        case .some(v): {}
        case .none: {}
    }
}
"""
    expect_exit(source, tmp_path, 6, "Reference not proven non-nil")


def test_match_expr_over_nil_ref_union_is_rejected(tmp_path):
    source = OPTION + """
main :: fn() {
    p: ref Maybe(i32) = nil
    x := match p {
        case .some(v): v
        case .none: 0
    }
}
"""
    expect_exit(source, tmp_path, 6, "Reference not proven non-nil")


def test_match_over_guarded_ref_union_and_ref_nil_check_stay_valid(tmp_path):
    source = BOX + OPTION + """
check_box :: fn(r: ref Box) i32 {
    match r {
        case nil: { ret 0 }
        else: { ret r.value }
    }
}
read_opt :: fn(p: ref Maybe(i32), q: ref Option(i32)) i32 {
    if p == nil or q == nil { ret 0 }
    match p {
        case .some(v): {}
        case .none(b): {}
    }
    a := match p {
        case .some(v): v
        case .none(b): 0
    }
    ret a + match q {
        case .some(v): v
        case .none(b): 0
    }
}
main :: fn() {
    b := Box{value: 3}
    o := Maybe(i32){some: 7}
    p := Option(i32){some: 4}
    x := check_box(b) + read_opt(o, p)
}
"""
    expect_ok(source, tmp_path)


# ---------------------------------------------------------------------------
# Critical #5: Generic float-to-int cast cast($T, float)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("expr", ["3.5", "200.0", "-1.0", "f"])
def test_generic_float_to_integer_cast_rejects_unproven_values(tmp_path, expr):
    source = f"""
convert :: fn(x: $T, f: f64) $T where T: Integer {{
    ret cast($T, {expr})
}}
main :: fn() {{
    y := convert(1, 1.0)
}}
"""
    expect_exit(source, tmp_path, 6, "float-to-int cast")


def test_generic_float_to_integer_cast_accepts_universally_fitting_literal(tmp_path):
    source = """
SmallInt :: @type_set(u8, u16)
convert_all :: fn(x: $T) $T where T: Integer {
    ret cast($T, 1.0)
}
convert_small :: fn(x: $T) $T where T: SmallInt {
    ret cast($T, 200.0)
}
main :: fn() {
    a := convert_all(1)
    b := convert_small(cast(u8, 1))
}
"""
    expect_ok(source, tmp_path)


# ---------------------------------------------------------------------------
# Critical #6: Caller-side call_arg UAF when later arg frees earlier ref arg
# ---------------------------------------------------------------------------


def test_fallback_callee_rejects_later_argument_freeing_earlier_ref_arg(tmp_path):
    source = BOX + """
free_it :: fn(p: ref Box) i32 {
    del p
    ret 1
}
use_both_fallback :: fn(a: ref Box, b: i32) i32 {
    if a == nil or b < 0 { ret 0 }
    ret a.value + b
}
main :: fn() {
    p := new Box
    if p == nil { ret }
    x := use_both_fallback(p, free_it(p))
}
"""
    expect_exit(source, tmp_path, 6, "Use after move or delete")


def test_exact_callee_rejects_later_argument_freeing_earlier_ref_arg(tmp_path):
    source = BOX + """
free_it :: fn(p: ref Box) i32 {
    del p
    ret 1
}
ignore_first :: fn(a: ref Box, b: i32) i32 {
    ret b
}
main :: fn() {
    p := new Box
    if p == nil { ret }
    x := ignore_first(p, free_it(p))
}
"""
    expect_exit(source, tmp_path, 6, "Use after move or delete")


def test_two_distinct_deletions_in_fallback_callee_stay_valid(tmp_path):
    source = BOX + """
two_drops :: fn(a: ref Box, b: ref Box) {
    while false {}
    del a
    del b
}
main :: fn() {
    p := new Box
    if p == nil { ret }
    q := new Box
    if q == nil { del p; ret }
    two_drops(p, q)
}
"""
    expect_ok(source, tmp_path)


# ---------------------------------------------------------------------------
# Critical #7: Stale obj_fact.known_length across side-effecting INDEX/SLICE
# ---------------------------------------------------------------------------


def test_side_effecting_index_read_refreshes_slice_length(tmp_path):
    source = """
g_slice: []i32
shrink :: fn() usize {
    arr: [1]i32 = [1]
    g_slice = arr[0..1]
    ret 0
}
main :: fn() {
    buf: [3]i32 = [10, 20, 30]
    g_slice = buf[0..3]
    i: usize = 2
    v := g_slice[if shrink() == 0 { i } else { i }]
}
"""
    expect_exit(source, tmp_path, 6, "Index not proven in bounds")


def test_side_effecting_index_write_refreshes_slice_length(tmp_path):
    source = """
g_slice: []i32
shrink :: fn() usize {
    arr: [1]i32 = [1]
    g_slice = arr[0..1]
    ret 0
}
main :: fn() {
    buf: [3]i32 = [10, 20, 30]
    g_slice = buf[0..3]
    i: usize = 2
    g_slice[if shrink() == 0 { i } else { i }] = 99
}
"""
    expect_exit(source, tmp_path, 6, "Index not proven in bounds")


def test_side_effecting_slice_end_refreshes_slice_length(tmp_path):
    source = """
g_slice: []i32
shrink :: fn() usize {
    arr: [1]i32 = [1]
    g_slice = arr[0..1]
    ret 0
}
main :: fn() {
    buf: [3]i32 = [10, 20, 30]
    g_slice = buf[0..3]
    end: usize = 2
    sub := g_slice[0..if shrink() == 0 { end } else { end }]
}
"""
    expect_exit(source, tmp_path, 6, "Slice bounds not proven")


# ---------------------------------------------------------------------------
# Modulo upper-bound proof (x % N)
# ---------------------------------------------------------------------------


def test_modulo_positive_constant_proves_array_index_in_bounds(tmp_path):
    source = """
get_usize :: fn() usize { ret 10 }
run :: fn(i: usize, seed: usize, signed_x: i32) i32 {
    arr: [6]i32 = [1, 2, 3, 4, 5, 6]
    pos := i % 6
    a := arr[pos]
    b := arr[(i + seed) % 6]
    c := arr[get_usize() % 4]
    if signed_x >= 0 {
        d := arr[cast(usize, signed_x % 6)]
        ret a + b + c + d
    }
    ret a + b + c
}
main :: fn() {
    x := run(11, 7, 3)
}
"""
    result = compile_program(source, tmp_path)
    assert int(result.exit_code) == 0, failure_text(result)
    approved = result.semantic_results["backend_plan"].approved
    index_proofs = [proof for (_, op), proof in approved.items() if op == "index"]
    assert len(index_proofs) == 4
    assert all(proof.proven for proof in index_proofs)


def test_modulo_exceeding_array_len_or_signed_negative_is_rejected(tmp_path):
    too_large = """
run :: fn(i: usize) i32 {
    arr: [6]i32 = [1, 2, 3, 4, 5, 6]
    pos := i % 7
    ret arr[pos]
}
main :: fn() { x := run(0) }
"""
    expect_exit(too_large, tmp_path, 6, "Index not proven in bounds")

    unguarded_signed = """
run :: fn(x: i32) i32 {
    ret cast(i32, 0) + (if x % 4 >= 0 { 1 } else { 0 })
}
"""
    # Check directly that signed x % 4 without non-negative guard does not prove < 4.
    signed_index = """
run :: fn(x: isize) i32 {
    arr: [4]i32 = [1, 2, 3, 4]
    y := x % 4
    if y >= 0 {
        ret arr[cast(usize, y)]
    }
    ret 0
}
main :: fn() { z := run(-1) }
"""
    expect_exit(signed_index, tmp_path, 6, "Index not proven in bounds")
