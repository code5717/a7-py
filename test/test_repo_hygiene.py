"""Repository hygiene invariants enforced mechanically by pytest.

Replaces prose-only rules with deterministic checks on:
1. No git-tracked files under `tmp/`.
2. Every `def test_*` function across `test/test_*.py` contains an assertion
   (directly or via a verified asserting helper).
3. `a7/backends/zig.py` gates safety-checked operations through `BackendPlan`
   and every `ObligationKind` in `a7/proof_discharge.py` has an explicit owner.
4. Production Python code (`a7/`, `scripts/`, `main.py`) contains no bare
   `assert` statements (`bandit B101` in `run_release_checks.sh`).
5. Zero `.pdf` files exist anywhere under `docs/` (inline documentation as Markdown).
"""

from __future__ import annotations

import ast
import subprocess
from pathlib import Path

from a7.proof_discharge import ObligationKind

ROOT = Path(__file__).resolve().parents[1]
TEST_DIR = ROOT / "test"


def _fn_directly_asserts(node: ast.AST) -> bool:
    for child in ast.walk(node):
        if isinstance(child, (ast.Assert, ast.Raise)):
            return True
        if isinstance(child, ast.Call):
            func = child.func
            if isinstance(func, ast.Attribute) and func.attr in {
                "raises",
                "warns",
                "fail",
            }:
                return True
            if isinstance(func, ast.Name) and func.id == "fail":
                return True
    return False


def _called_names(node: ast.AST) -> set[str]:
    names: set[str] = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            if isinstance(child.func, ast.Name):
                names.add(child.func.id)
            elif isinstance(child.func, ast.Attribute):
                names.add(child.func.attr)
    return names


def _resolve_module_asserting_functions(paths: list[Path]) -> tuple[dict[str, set[str]], list[tuple[str, int, str]]]:
    """Iteratively propagate assertion presence across test helpers and modules."""
    module_defs: dict[str, dict[str, set[str]]] = {}
    module_imports: dict[str, list[tuple[str, str, str]]] = {}
    asserting: dict[str, set[str]] = {}
    all_tests: list[tuple[str, int, str]] = []

    for path in paths:
        mod = path.stem
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        defs: dict[str, set[str]] = {}
        direct: set[str] = set()
        imports: list[tuple[str, str, str]] = []

        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                for alias in node.names:
                    if alias.name != "*":
                        imports.append((node.module, alias.name, alias.asname or alias.name))

        for node in tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and isinstance(node.value, ast.Name):
                        defs[target.id] = {node.value.id}
            elif isinstance(node, ast.FunctionDef):
                defs[node.name] = _called_names(node)
                if _fn_directly_asserts(node):
                    direct.add(node.name)
                if path.name.startswith("test_") and node.name.startswith("test_"):
                    all_tests.append((mod, node.lineno, node.name))
            elif isinstance(node, ast.ClassDef):
                for member in node.body:
                    if isinstance(member, ast.FunctionDef):
                        qual = f"{node.name}.{member.name}"
                        calls = _called_names(member)
                        defs[qual] = calls
                        defs[member.name] = defs.get(member.name, set()) | calls
                        if _fn_directly_asserts(member):
                            direct.add(qual)
                            direct.add(member.name)
                        if path.name.startswith("test_") and member.name.startswith("test_"):
                            all_tests.append((mod, member.lineno, qual))

        module_defs[mod] = defs
        module_imports[mod] = imports
        asserting[mod] = direct

    # Bounded fixed-point propagation across local and imported test helpers.
    total_defs = sum(len(defs) for defs in module_defs.values())
    max_iterations = total_defs + len(paths) + 1
    changed = True
    for _ in range(max_iterations):
        if not changed:
            break
        changed = False
        for mod, imports in module_imports.items():
            mod_asserting = asserting[mod]
            for src_mod, orig_name, local_name in imports:
                if src_mod in asserting and orig_name in asserting[src_mod]:
                    if local_name not in mod_asserting:
                        mod_asserting.add(local_name)
                        changed = True
        for mod, defs in module_defs.items():
            mod_asserting = asserting[mod]
            for fn_name, callees in defs.items():
                if fn_name not in mod_asserting and (callees & mod_asserting):
                    mod_asserting.add(fn_name)
                    changed = True

    if changed:
        raise RuntimeError("Assertion-propagation fixed point did not converge")
    return asserting, all_tests


def test_no_git_tracked_files_under_tmp():
    result = subprocess.run(
        ["git", "ls-files", "tmp"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    tracked = [line for line in result.stdout.splitlines() if line.strip()]
    assert tracked == [], f"Files under tmp/ must not be git-tracked: {tracked}"


def test_every_test_function_contains_an_assertion():
    helper_paths = [
        TEST_DIR / "conftest.py",
        TEST_DIR / "pipeline_helpers.py",
        TEST_DIR / "native_profiles.py",
    ]
    test_paths = sorted(TEST_DIR.glob("test_*.py"))
    asserting, all_tests = _resolve_module_asserting_functions(helper_paths + test_paths)

    assert len(all_tests) > 2000, f"Expected full test suite scan, found only {len(all_tests)}"
    missing = [
        f"test/{mod}.py:{lineno} {name}"
        for mod, lineno, name in all_tests
        if name not in asserting[mod]
    ]
    assert missing == [], "Test functions without any assertion or asserting helper:\n" + "\n".join(missing)


def test_zig_backend_consumes_safety_plan_obligations():
    zig_source = (ROOT / "a7" / "backends" / "zig.py").read_text(encoding="utf-8")
    safety_source = (ROOT / "a7" / "passes" / "safety.py").read_text(encoding="utf-8")
    zig_tree = ast.parse(zig_source, filename="a7/backends/zig.py")

    # 1. Verify _require_backend_approval delegates directly to self._backend_plan.require.
    require_helper_calls_plan = False
    required_ops: set[str] = set()
    dynamic_op_callsites = 0
    uses_nonwrap_approval = False

    for node in ast.walk(zig_tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_require_backend_approval":
            for inner in ast.walk(node):
                if (
                    isinstance(inner, ast.Call)
                    and isinstance(inner.func, ast.Attribute)
                    and inner.func.attr == "require"
                ):
                    require_helper_calls_plan = True
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr == "_require_backend_approval" and len(node.args) >= 2:
                arg = node.args[1]
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    required_ops.add(arg.value)
                else:
                    dynamic_op_callsites += 1
            elif node.func.attr == "is_approved" and len(node.args) >= 2:
                if "_nonwrap" in ast.unparse(node.args[1]):
                    uses_nonwrap_approval = True

    assert require_helper_calls_plan, "ZigCodeGenerator._require_backend_approval must call BackendPlan.require()"
    assert {"cast", "index", "slice", "deref"}.issubset(required_ops), (
        f"Missing required BackendPlan approvals in zig.py: {required_ops}"
    )
    assert dynamic_op_callsites >= 2, "Expected dynamic div/mod BackendPlan approval calls in zig.py"
    assert uses_nonwrap_approval, "Expected BackendPlan.is_approved(..., '*_nonwrap') check in zig.py"

    # 2. Every ObligationKind must be accounted for across backend-gated, frontend-only, or reserved.
    backend_plan_gated = {
        ObligationKind.CAST,
        ObligationKind.DIVISOR_NONZERO,
        ObligationKind.INDEX_IN_BOUNDS,
        ObligationKind.SLICE_IN_BOUNDS,
        ObligationKind.REF_NON_NIL,
        ObligationKind.INTEGER_OVERFLOW,
    }
    # MOVE_VALID (use-after-del/borrow-delete) and INITIALIZED (uninitialized fn value)
    # are rejected in SafetyProofPass before codegen; Zig lowers valid IR unconditionally.
    frontend_enforced_only = {
        ObligationKind.MOVE_VALID,
        ObligationKind.INITIALIZED,
    }
    # UNION_FIELD is reserved in ObligationKind; tagged-union exhaustiveness is currently
    # enforced in SemanticValidationPass and active-field checks in Zig/safety.
    reserved_not_yet_plan_gated = {
        ObligationKind.UNION_FIELD,
    }

    all_accounted = backend_plan_gated | frontend_enforced_only | reserved_not_yet_plan_gated
    assert all_accounted == set(ObligationKind), (
        f"Unclassified ObligationKind: {set(ObligationKind) - all_accounted}"
    )
    assert not (backend_plan_gated & frontend_enforced_only)
    assert not (backend_plan_gated & reserved_not_yet_plan_gated)
    assert not (frontend_enforced_only & reserved_not_yet_plan_gated)

    for kind in backend_plan_gated | frontend_enforced_only:
        assert f"ObligationKind.{kind.name}" in safety_source, (
            f"SafetyProofPass does not construct ObligationKind.{kind.name}"
        )


def test_no_bare_assert_in_production_code():
    """Fail fast on bare `assert` in production code (matches `bandit B101`)."""
    production_files = sorted(
        list((ROOT / "a7").rglob("*.py"))
        + list((ROOT / "scripts").rglob("*.py"))
        + [ROOT / "main.py"]
    )
    assert production_files, "Expected production Python files under a7/, scripts/, and main.py"

    violations: list[str] = []
    max_nodes_per_file = 2_000_000
    for path in production_files:
        source = path.read_text(encoding="utf-8")
        lines = source.splitlines()
        tree = ast.parse(source, filename=str(path))
        stack: list[ast.AST] = [tree]
        visited = 0
        while stack:
            visited += 1
            assert visited <= max_nodes_per_file, f"AST node limit exceeded in {path}"
            node = stack.pop()
            if isinstance(node, ast.Assert):
                line_text = lines[node.lineno - 1] if 0 < node.lineno <= len(lines) else ""
                if "# nosec B101" not in line_text:
                    rel = path.relative_to(ROOT)
                    violations.append(f"{rel}:{node.lineno}: {line_text.strip()}")
            stack.extend(ast.iter_child_nodes(node))

    assert violations == [], (
        "Bare `assert` statements in production code are rejected by `bandit B101` "
        "(enforced in `run_release_checks.sh`) and stripped under `python -O`; "
        "replace them with explicit `if ...: raise ...` checks (or `# nosec B101` if justified):\n"
        + "\n".join(violations)
    )


def test_no_pdfs_in_docs():
    """Ensure all documentation under `docs/` is inlined as text/Markdown without PDFs."""
    docs_dir = ROOT / "docs"
    assert docs_dir.is_dir(), f"Expected docs directory at {docs_dir}"
    pdfs = sorted(
        str(path.relative_to(ROOT))
        for path in docs_dir.rglob("*")
        if path.is_file() and path.suffix.lower() == ".pdf"
    )
    assert pdfs == [], f"PDF files are forbidden under docs/; inline as Markdown instead: {pdfs}"
