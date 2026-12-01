# doc-update description-trigger fixture

Checks **skill selection only**: hand a clean executor the names and descriptions of this skill and its neighbors (agents-md-edit, doc-compact, doc-init), the "Request" column below, and the "Expected" options — never the skill bodies. Record the first skill it would load and compare against "Expected". Must be re-run after any description change.

| ID | Type | Request | Expected | Note |
|---|---|---|---|---|
| P1 | positive | The task is done — check whether anything from it should be captured in the docs. | doc-update | Knowledge capture at task closure |
| P2 | positive | We only diagnosed the cause this time and changed no code — record the conclusion so we don't re-investigate. | doc-update | Investigation-only Q&A is also captured |
| P3 | positive | This troubleshooting conclusion is generic — promote it to the cross-project shared guide. | doc-update | Route to the shared authority |
| N1 | negative | Add this rule to the project's AGENTS.md. | agents-md-edit | AGENTS.md-only edit |
| N2 | negative | The whole doc set is bloated — run a full compaction audit. | doc-compact | Multi-doc bloat audit |
| N3 | negative | We just took over a project with no docs at all — build documentation coverage. | doc-init | Build from zero |
