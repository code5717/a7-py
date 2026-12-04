# A7 v1 plan

The [delivery roadmap](delivery-roadmap.md) tracks work order and completion
evidence. [Status](../STATUS.md) tracks implemented behavior and gaps.

## Current delivery sequence

| Need | Start here |
| --- | --- |
| Read the latest dated handoff | [October 19 handoff](handoffs/HANDOFF-2026-10-19.md) |
| Read the preceding handoff | [October 18 handoff](handoffs/HANDOFF-2026-10-18.md) |
| Browse all dated handoffs | [Dated handoffs index](handoffs/README.md) |
| Check an approval and its exact limits | [Decision ledger](decisions.md) |
| Check current enforcement | [Safety contract](../SAFETY_CONTRACT.md) |
| Find verification and packaging commands | [Release checklist](../RELEASE.md) |

[Decision L73](decisions.md#full-v1-completion-boundary-2026-10-07) defines
the V1 publication requirements, including evidence of GPU execution.
[Decision L75](decisions.md#gpu-execution-deferred-for-zig-research-2026-10-07)
defers GPU execution work. The [delivery roadmap](delivery-roadmap.md) defines
the active CPU/compiler scope and completion criteria.

## Proposals and research

| Need | Start here |
| --- | --- |
| Prepare or review a proposal | [Decision packets](packets/README.md) |
| Study the proposed automatic-memory design | [Memory plan](memory.md) and [brainstorm record](memory-brainstorm.md) |
| Find advisory studies | [Research index](research/README.md) |
| Trace ideas from other languages | [Language inspirations](../inspirations.md) |

The decision ledger records user approvals. The release checklist and roadmap
describe the checks and evidence required for release qualification.

## Where things go

| Material | Where it belongs |
| --- | --- |
| Current todos and dispositions | [Status](../STATUS.md) and [delivery roadmap](delivery-roadmap.md) |
| User decisions | [Decision ledger](decisions.md), with the user's wording and scope |
| Session evidence | Dated files under [`handoffs/`](handoffs/README.md). Preserve prior snapshots and record new progress in Status and the roadmap. |
| Advisory research | [Plan research](research/README.md). Label proposals, approved behavior, and observed implementation. |
| Scratch and raw evidence | `tmp/<topic>-YYYY-MM-DD/`. Preserve every path the docs cite. |

## Historical plan and audits

The [archived plan](archive/v1-plan-before-2026-10-16.md) preserves the plan
started on 2026-09-15, including dated probes and proposed work tracks.
Related records include the [execution record](execution.md),
[fix-program plans](fix-program/README.md),
[language audit checklist](audit/language-audit-checklist.md), and
[historical open items](audit/open-items.md). Earlier dated handoffs:
[2026-09-20](handoffs/HANDOFF-2026-09-20.md), [2026-10-02](handoffs/HANDOFF-2026-10-02.md),
[2026-10-09](handoffs/HANDOFF-2026-10-09.md), [2026-10-16](handoffs/HANDOFF-2026-10-16.md),
and [2026-10-17](handoffs/HANDOFF-2026-10-17.md).

The links below preserve the section anchors used in earlier citations. Use
the ledger and roadmap to check the current disposition of an archived item.

- <a id="summary"></a>[Summary](archive/v1-plan-before-2026-10-16.md#summary)
- <a id="direction"></a>[Direction](archive/v1-plan-before-2026-10-16.md#direction)
- <a id="approval-gates"></a>[Approval gates](archive/v1-plan-before-2026-10-16.md#approval-gates)
- <a id="g1-floating-point-details"></a>[G1. Floating-point details](archive/v1-plan-before-2026-10-16.md#g1-floating-point-details)
- <a id="g2-ownership-and-reference-surface"></a>[G2. Ownership and reference surface](archive/v1-plan-before-2026-10-16.md#g2-ownership-and-reference-surface)
- <a id="g3-numeric-rules-beyond-wrapping"></a>[G3. Numeric rules beyond wrapping](archive/v1-plan-before-2026-10-16.md#g3-numeric-rules-beyond-wrapping)
- <a id="g4-function-values-and-the-recursion-ban"></a>[G4. Function values and the recursion ban](archive/v1-plan-before-2026-10-16.md#g4-function-values-and-the-recursion-ban)
- <a id="g5-errors-matching-and-composite-values"></a>[G5. Errors, matching and composite values](archive/v1-plan-before-2026-10-16.md#g5-errors-matching-and-composite-values)
- <a id="g6-source-text-modules-and-tooling"></a>[G6. Source text, modules and tooling](archive/v1-plan-before-2026-10-16.md#g6-source-text-modules-and-tooling)
- <a id="g7-concurrency"></a>[G7. Concurrency](archive/v1-plan-before-2026-10-16.md#g7-concurrency)
- <a id="g8-ai-contracts"></a>[G8. AI contracts](archive/v1-plan-before-2026-10-16.md#g8-ai-contracts)
- <a id="g9-release-posture"></a>[G9. Release posture](archive/v1-plan-before-2026-10-16.md#g9-release-posture)
- <a id="work-tracks"></a>[Work tracks](archive/v1-plan-before-2026-10-16.md#work-tracks)
- <a id="documentation-defects-for-track-0"></a>[Documentation defects for track 0](archive/v1-plan-before-2026-10-16.md#documentation-defects-for-track-0)
- <a id="defects-reproduced-in-wave-0"></a>[Defects reproduced in Wave 0](archive/v1-plan-before-2026-10-16.md#defects-reproduced-in-wave-0)
- <a id="ai-sequence"></a>[AI sequence](archive/v1-plan-before-2026-10-16.md#ai-sequence)
- <a id="test-plan"></a>[Test plan](archive/v1-plan-before-2026-10-16.md#test-plan)
- <a id="assumptions"></a>[Assumptions](archive/v1-plan-before-2026-10-16.md#assumptions)
