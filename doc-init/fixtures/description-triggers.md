# doc-init description-trigger fixture

Checks **skill selection only**: hand a clean executor the names and descriptions of this skill and its neighbors (doc-update, doc-compact, agents-md-edit), the "Request" column below, and the "Expected" options — never the skill bodies. Record the first skill it would load and compare against "Expected". Must be re-run after any description change.

| ID | Type | Request | Expected | Note |
|---|---|---|---|---|
| P1 | positive | This repo has no docs at all — set up documentation for it. | doc-init | Build documentation coverage from zero |
| P2 | positive | I just took over this project — set up the documentation system for me. | doc-init | Project takeover |
| P3 | positive | The global documentation governance contract is outdated — upgrade it. | doc-init | Install/upgrade the global documentation lifecycle preset |
| N1 | negative | Add the deployment pitfall we just hit to the existing deployment doc. | doc-update | Incremental update |
| N2 | negative | There are too many docs and they're a mess — compress everything and fix navigation. | doc-compact | Compaction audit |
| N3 | negative | Add a coding convention to the project's AGENTS.md. | agents-md-edit | AGENTS.md-only edit |
