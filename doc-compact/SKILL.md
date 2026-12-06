---
name: doc-compact
description: "Audit and compress bloated or redundant project documentation and repair broken navigation while preserving adopted behavior. Use for collection-wide cleanup, including oversized instruction files or malformed CLAUDE.md. For a single finding, initial setup, or AGENTS.md-only edits, use doc-update, doc-init, or agents-md-edit respectively."
---

# Documentation compaction

Audit and compress documentation while preserving adopted behavior, evidence and discoverability. Follow the installed lifecycle and environment policies; use `agents-md-edit` for AGENTS.md edits. Delegate only under current user authorization.

## Choose the work

- **Read-only audit:** run `python3 scripts/audit.py PROJECT_ROOT` and inspect actual coverage, misplaced/repeated content and relevant authority. Use the audit sections of [maintenance workflow](references/maintenance-workflow.md#step-2--read-only-audit). Do not install presets, stamp or repair files.
- **Bounded cleanup:** inspect the affected domain and overlapping references, then use the relevant structure/compression/verification sections of that workflow. Do not expand a small request into a repository census.
- **Whole-project cleanup:** read [maintenance workflow](references/maintenance-workflow.md). Discover effective global instructions, audit each actual documentation host, decide structure by readability, compress content and verify the full requested scope.

## Preservation and verification

Change generated or inherited rules through their actual source; preserve managed markers and valid coverage. Use concise content summaries (target ≤ 200 chars/row) with the shared relevance instruction, without arbitrary reading quotas. Compression does not drop scope, exceptions, timing, evidence or machine-parsed literals.

Structural subtraction priorities (apply whenever flagged by `scripts/audit.py` / `doc-init/scripts/doc_nav_lint.py`):
- **Current-state vs. history separation:** On `> 40 KB` living KBs, keep current active topology/rules in the top 15–25 KB and archive dated migration logs and retired systems into `archive/`.
- **Mandatory TOC & monolith splitting:** Add or refresh an anchored TOC on any `> 25 KB` doc via `python3 <DOC_INIT_DIR>/scripts/generate_toc.py --root <project-root> --min-kb 25` (preserves curated `§0` tables unless `--replace-existing`); split `> 60 KB` multi-topic gotcha/guide monoliths into focused sibling docs and converge multi-index duplicates to one primary index.
- **Troubleshooting aging & partitioning:** Partition large troubleshooting indexes (`> 30` rows) by domain and archive dated incident records older than 60–90 days once their lessons are fully absorbed into standing guides.

Read [compression guide](references/compression-guide.md) before substantive compression. Distinguish a smaller file from preserved behavior: run a **pre/post anti-over-compression guard audit** on deleted clauses to ensure no anti-rationalization/anti-exemption guard, anti-scope-creep boundary, cross-rule carve-out, or lifecycle/artifact safety guard was silently trimmed as filler prose. Check navigation, source/path liveness, ordinary and exceptional scenarios, and required compact-stamp coverage. Report per-domain results and unresolved factual contradictions; a successful script or stamp is limited coverage evidence.

## Migration completion and stop rule

An authorized knowledge migration is complete when the shared authority preserves the reusable knowledge's applicability and exceptions, local product contracts and evidence remain intact, generic duplication is replaced where safe, and content rereading plus navigation checks reveal no unresolved material defect. For multi-file work, reuse one concise source → authority → local retention/outcome table when useful; a small edit needs no extra ledger.

After accepted changes pass the scoped checks, close out rather than starting another harvest or wording pass. Reopen for a concrete defect, contradiction, missed authorized item, or new user direction. Additional reviews need a specific unresolved question; optional polish alone does not require another cycle.
