---
name: doc-init
description: "Set up or restore project documentation coverage, or install or upgrade the global documentation lifecycle preset. Use for project creation, takeover, broad coverage gaps, or an outdated preset. For incremental updates, compaction, or AGENTS.md-only edits, use doc-update, doc-compact, or agents-md-edit respectively."
---

# Documentation initialization

Establish missing project documentation or refresh stale coverage. This skill owns **0→1 project doc setup**, the **canonical thin `Project Documentation Management` preset source** (`scripts/insert_doc_governance.py`), the **shared structural lint engine** (`scripts/doc_nav_lint.py`), and the **shared anchored-TOC generator** (`scripts/generate_toc.py`, reused by `doc-update` and `doc-compact`). Detailed incremental capture belongs to `doc-update`, root/index editing to `agents-md-edit`, and structural subtraction to `doc-compact`. Delegate only under current user authorization.

## Choose the work

- **Global preset installation/upgrade:** read the global-file discovery and upgrade sections of [maintenance workflow](references/maintenance-workflow.md#phase-1-validate-and-repair-global-ai-instruction-files). Discover real global targets and use `scripts/insert_doc_governance.py`; never inject into a product AGENTS.md.
- **Project creation or takeover:** read the project workflow in [maintenance workflow](references/maintenance-workflow.md#phase-2-initialize-the-current-projects-documentation-system). Discover declared standards, existing docs and real domain boundaries before generating material. Record durable decisions before implementation.
- **Existing project coverage refresh:** use the affected-domain sections of that workflow. Prefer current authoritative documents; do not regenerate unrelated coverage.

Read workflow references only when the selected phase needs them. Code, logs, database evidence, Git history and user decisions serve different questions; apply the workflow's evidence and data-safety boundaries rather than reading every source by default.

## Completion

Verify product truth, doc reachability, portable paths, content-summary navigation, conflicts and the actual runtime path when applicable. Report covered domains, remaining limits and any source changes. No unverified requirement is adopted merely because it appears in a template.
