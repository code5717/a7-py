# Audit index

Audit reports are dated evidence. They do not replace the current
[status](../STATUS.md), [decision ledger](../plan/decisions.md), or
[delivery roadmap](../plan/delivery-roadmap.md). Check those records and the current code
before treating an old finding as open or resolved.

| Date | Scope and entry point |
| --- | --- |
| 2026-11-12 | [Zig 0.17.1 upgrade verification](2026-11-12-zig-0.17.1-upgrade.md) |
| 2026-11-12 | [Push checkpoint and earlier toolchain limits](2026-11-12-push-checks.md) |
| 2026-10-17 | [Scalar declaration stores](2026-10-17-scalar-store.md) and [allocation field-prefix lookup](2026-10-17-field-prefix.md) |
| 2026-10-16 | [L67 public-input benchmark promotion](2026-10-16-l67-promotion.md) |
| 2026-10-08 | [Constrained generic example](2026-10-08-generics-example.md), [L67 benchmark promotion](2026-10-08-l67-promotion.md), and [payload/local-module examples](2026-10-08-payload-module-examples.md) |
| 2026-10-07 | [Compiler repair qualification and snapshot boundaries](2026-10-07/qualification.md) |
| 2026-10-04 | [Whole-repository audit, repair plan and stdlib proposal](2026-10-04/README.md) |
| 2026-09-20 | [Core V1 implementation evidence](2026-09-20-core-v1/README.md) |
| 2026-09-20 | [V1 foundation batch](2026-09-20-v1-foundations/README.md) |
| 2026-09-20 | [Resumed-V1 safety candidate](2026-09-20-resumed-v1/safety-candidate.md) |
| 2026-09-19 | [GLM language audit repairs](../../site/docs/audits/glm-5.3-remediation.md) |
| 2026-09-19 | [Repository cleanup and verification](2026-09-19/README.md) |
| 2026-09-18 | [Language gaps, production workflows, modules, stdlib, and test quality](2026-09-18/README.md) |
| 2026-09-16 | [Compiler baseline and stage reviews](2026-09-16/baseline.md) and [inventory reproductions](../plan/audit/2026-09-16-inventory-repro.md) |
| 2026-09-14 | [Compiler, security, release, and documentation baseline](2026-09-14/README.md) |

The [historical language audit checklist](../plan/audit/language-audit-checklist.md)
maps the dated audit coverage. [Historical open items](../plan/audit/open-items.md)
preserves findings that lacked owners at that time. Current work belongs in
STATUS and the delivery roadmap.
Keep Markdown audit reports at their existing paths so older citations remain
usable. Raw probe archives (`.tar.gz`), JSONL event transcripts (`.jsonl`),
archived browser screenshots (`.png`), and raw non-Markdown probe/log/JSON/repro
dumps were pruned from the working tree to keep repository documentation clean;
those raw artifacts remain recoverable from Git history before this cleanup.
