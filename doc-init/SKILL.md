---
name: doc-init
description: "Establish documentation coverage from zero for a new or newly taken-over project, refresh broadly missing or stale coverage, and install or upgrade the global documentation lifecycle preset in global instruction files. Use when a project has no docs structure or domain coverage, on project creation or takeover, or when the global documentation contract is missing or outdated. Not for incremental updates (→ doc-update), compression (→ doc-compact), or AGENTS.md edits (→ agents-md-edit)."
---

# Documentation initialization

Establish missing project documentation or refresh stale coverage. Follow the installed documentation lifecycle; environment instructions own language, memory, permissions, release, model selection and paths. Use `agents-md-edit` for deliberate AGENTS.md changes. Delegate only under current user authorization.

## Choose the work

- **Global preset installation/upgrade:** read the global-file discovery and upgrade sections of [maintenance workflow](references/maintenance-workflow.md#phase-1-validate-and-repair-global-ai-instruction-files). Discover real global targets and use `scripts/insert_doc_governance.py`; never inject into a product AGENTS.md.
- **Project creation or takeover:** read the project workflow in [maintenance workflow](references/maintenance-workflow.md#phase-2-initialize-the-current-projects-documentation-system). Discover declared standards, existing docs and real domain boundaries before generating material. Record durable decisions before implementation.
- **Existing project coverage refresh:** use the affected-domain sections of that workflow. Prefer current authoritative documents; do not regenerate unrelated coverage.

Read workflow references only when the selected phase needs them. Code, logs, database evidence, Git history and user decisions serve different questions; apply the workflow's evidence and data-safety boundaries rather than reading every source by default.

## Completion

Verify product truth, doc reachability, portable paths, content-summary navigation, conflicts and the actual runtime path when applicable. Report covered domains, remaining limits and any source changes. No unverified requirement is adopted merely because it appears in a template.
