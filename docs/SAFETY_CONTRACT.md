# A7 Compiler Safety Contract

This document defines the compiler's safety requirements. It is not a guarantee
that every accepted program is safe. When the compiler cannot prove a required
safety condition before emitting Zig, it must reject the operation. Alias and
lifetime analysis remain incomplete.

Two earlier audits reproduced accepted programs that trapped at runtime. The
safety pass now joins facts at branches, after loops (since loops may run zero
times), and at every exit of a block with `defer`; keys facts by declaration;
and clears facts about file-scope variables across non-stdlib calls. Passing
those regressions does not prove safety for arbitrary programs.

This contract governs compile-time safety, not runtime sandboxing. Compiled A7
programs have full access to whatever the host process and Zig toolchain allow.

## Pipeline Ownership

Frontend stages split safety responsibilities as follows:

1. **Type checking** resolves base types, symbols, signatures, and literal
   values. It does not prove risky operations safe.
2. **Semantic validation** rejects illegal constructs such as recursion,
   invalid `del`, unsupported imports, and cut syntax.
3. **Safety proof analysis** tracks internal facts and collects obligations for
   risky operations.
4. **Proof discharge** proves obligations or emits compile-time diagnostics.
   `a7/proof_discharge.py` records kind, evidence, or rejection outcomes,
   including milestones for constant-fold congruence, recursion-ban graph
   soundness, and tagged-union match exhaustiveness (see
   [P-PROOF](plan/packets/P-PROOF-discharge-milestones.md)). This is not a
   CompCert-style verified-compiler claim.
5. **Backend planning** records each approved lowering in `BackendPlan` inside
   `a7/proof_discharge.py`.
6. **Zig codegen** consumes `BackendPlan` and must not independently approve an
   unsafe lowering.

## Internal Facts

Facts are internal compiler state, not public language types. The safety pass
tracks:

- integer intervals and non-zero values
- known array, slice, and string lengths
- nil and non-nil reference state
- initialized, moved, and deleted bindings
- allocation identities shared by direct aliases, tracked fields, and tracked
  literal-index fixed-array elements on straight-line paths
- enum or union discriminants
- operation-specific backend approvals

The pass learns facts from literals, types, guards, early returns, loop
shapes, and prior statements. When a fact is missing or invalidated, the
compiler rejects the dependent operation. Because invalidation across mutations
and calls is conservative, loops and calls may require an explicit re-guard.

## Risky Operations

| Operation | Required proof | Backend approval |
| --- | --- | --- |
| Numeric cast | primitive cast is classified and range-safe | `cast` |
| Division or modulo | divisor is non-zero | `div`, `mod`, `div_assign`, `mod_assign` |
| Indexing | index is `usize` or non-negative literal, and `0 <= index < len` | `index` |
| Slicing | `0 <= start <= end <= len` | `slice` |
| Ref field access or dereference | reference is proven non-nil | `deref` |
| Assignment through ref | target reference is proven non-nil | `deref` |
| Use after `del` | referenced allocation has not been deleted | semantic rejection |
| Integer `+`, `-`, `*` and compound forms | defined wrapping lowering | no overflow proof required |
| Union payload access | active discriminant is proven | union approval |

### Reference-array indexing and Boolean guards

- Reference-to-fixed-array indexing requires both `index` and `deref`
  approvals. The declared array length gives the bound, and a guarded or
  borrowed non-nil reference supplies the dereference proof. Primitive element
  writes propagate to callers, while unresolved indexed call requirements
  reject even when a summary exists (including `--lib`).
- Resolved functions whose body is a single Boolean-literal return supply
  indexed guard facts for direct, forwarded, and stable local-alias calls while
  preserving call and argument evaluation. Conditional, effectful, and deferred
  helpers stay unknown.
- Eligible local Boolean cells and value parameters supply indexed guard facts
  from bare, negated, and literal-comparison conditions. Early returns keep the
  surviving fact, copies keep their evaluated value, and assignments or loop
  writes invalidate affected facts. Captured or reference-exposed cells, fields,
  and globals are excluded.
- True or unknown guards paired with `nil` reject at semantic exit 6; an
  unguarded symbolic `read(nil, b)` wrapper rejects even if callers pass `false`.
- Unresolved nil-call conditions, effectful indices, selected reference-array
  fields, mutable or captured callable origins, `ref` slicing, and general
  reference-element ownership remain incomplete.

### Allocation identity and bounded call effects

- The safety pass enforces deletion checks for direct reference aliases,
  tracked fields, and exact literal-index fixed-array elements, keeping
  allocation identity through reference/array copies and represented
  conditionals. Replacing a slot does not retarget a saved reference.
- Dynamic-index stores on tracked arrays invalidate matching tracked element
  aliases and length relations. Stores through a selected multi-allocation
  holder join old and new candidate `@allocation:` field facts and synchronize
  overlapping binding-keyed field paths (`_overlapping_field_paths` and
  `_sync_overlapping_field_aliases` in `a7/passes/safety.py`), so
  joined-allocation nil-writes (`b.ptr = nil`) invalidate overlapping `a.ptr`
  `non_nil` facts without altering independent by-value struct copies.
  Deleting a joined-allocation selected field (`del b.ptr`) marks overlapping
  selected allocations moved, and passing an implicitly borrowed non-heap
  lvalue (`implicit_ref_args`) to a deleting function is rejected at semantic
  exit 6. `match` statements and expressions that inspect a `ref` tagged union
  require a non-nil proof on the scrutinee.
- Unknown writes, views, and mutable array borrows clear stale slot identities
  to avoid false rejections. Broader slice and correlated container identities
  wait on [P-REF-container-identities](plan/packets/P-REF-container-identities.md).
- Eligible loop counters keep facts across proved readonly calls, represented
  returned-reference forwarding, and writes to distinct owned storage.
- Primitive field and index lvalues passed to `ref` parameters publish writes to
  their storage; only proved slot-only effects keep local-slot precision across
  handle calls. These bounded repairs preserve the valid and unsafe controls
  approved in [L74](plan/decisions.md) without providing general lifetime safety
  or automatic memory management.
- Ordered-callee-effect replay handles direct, local-alias, and forwarded
  reference-field replacement/deletion with at most one conditional across the
  call expansion, source-sized work budget, block/return exits, and LIFO
  defers. Direct global reference stores compose with captured arguments,
  return origins, and deletion origins. General combinations of loops, match,
  by-value aggregate copies, short-circuit expressions, unknown callees, and
  multi-allocation selected arguments remain incomplete.
- Trials `68f` (unsafe acceptance) and `f521` (false valid rejection) stay
  excluded; conditional origin relations and callee preconditions remain open.

### Readonly, entry-point, and direct-call checks

- A rejection-only readonly-call check rejects proved nil field reads across
  known calls, local Boolean branches, LIFO defers, and certified finite loops
  at semantic exit 6. Unsupported globals, reference fields, containers,
  nonliteral captures, effectful callees, and budget-excluded summaries remain
  incomplete; an unknown predicate is never a safety proof.
- The executable-entry check runs the entry file's parameterless `main`
  declaration against its complete readonly summary, exiting 6 on a proved
  reachable nil read (naming callee file, line, and column). Imported or nested
  `main` functions do not trigger this check, and `--lib` has no entry root.
- Uninitialized function-pointer locals reject on proved-uninitialized use at
  semantic exit 6, including uncertain joins after partial assignment;
  uninitialized struct-field and array-element function-pointer slots remain
  open.
- A bounded direct-call repair propagates selected `ref` or `nil` returns for
  bodies using only blocks, Boolean-literal/parameter conditions, and `ref` or
  `nil` returns when all Boolean arguments are literals. Nonliteral Boolean
  arguments, aliased parameter types, indirect calls, and effectful bodies are
  excluded.

### Loops and arithmetic edges

- The one-trip loop proof accepts separate positive increments on alternative
  paths when every backedge crosses the loop bound without wrapping, while
  continuing to reject unproven multi-trip deletion. General loop invariants
  and termination are out of scope.
- Runtime shift counts are checked at runtime in every profile. Positive
  constant modulo (`x % N` with `x >= 0` and `N > 0`) proves `0 <= x % N < N`
  for bounds checks. Signed `MIN / -1`, `-MIN`, and `abs(MIN)` wrap to defined
  results. Union discriminant proofs and complete ownership analysis remain
  active work.

The combined stage13 source passed the full release gate. See the
[qualification record](audits/2026-10-07/qualification.md) for its manifest
and the failed stage10 gate, and see [Status](STATUS.md) for current open
gaps.

## Reference Surface

Public address and dereference syntax is absent. Users do not write `.adr`,
`.val`, prefix `&`, prefix `*`, or public borrow/mutate/consume modes. Pass
lvalues directly to `ref` parameters and access struct fields directly after nil
proofs.

`ref T` currently represents a nullable heap reference. The planned split is:

- `ref T`: proven non-null reference
- optional `ref T`: maybe-null reference
- `nil`: assignable only to optional refs
- `new T`: returns an optional ref

Until that split lands, the safety pass treats `new` and `nil` references as
maybe nil and requires a proof before field access or dereference.

## Ownership Surface

Current public rules:

- value types copy by value
- heap refs from `new` must be cleaned up with `del` or `defer del`
- direct use after `del` is a compile-time error
- assignment after `del` reinitializes the binding
- implicit deep copy is absent

The [memory plan](plan/memory.md) proposes automatic memory management under
ledger decisions L15–L21 instead of an earlier affine/`clone` proposal. Neither
proposal describes implemented guarantees today.

## Backend Rule

Codegen must call `BackendPlan.require(node, operation)` before lowering any
approved risky operation. Approval is per operation: an `index` approval does
not authorize `cast`, `deref`, or any other lowering. Missing or mismatched
approvals are compiler bugs and must fail codegen.

## Open alias and discharge work

General alias analysis across containers, global nil-state summaries,
stack-escape proofs, and broader formal discharge remain incomplete
([Status](STATUS.md)). Targeted remediation fixes in `a7/passes/safety.py`
closed joined-allocation field-nil invalidation, joined-allocation
selected-field `del` tracking, `implicit_ref_args` deletion of non-heap
values, `ref` tagged-union `match` non-nil proofs, caller-side argument
use-after-delete rechecks, and `x % N` upper-bound proofs, while broader
safety-alias tracks remain open.
