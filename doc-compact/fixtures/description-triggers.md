# doc-compact description-trigger fixture

Checks **skill selection only**: hand a clean executor the names and descriptions of this skill and its neighbors (doc-update, doc-init, agents-md-edit), the "Request" column below, and the "Expected" options — never the skill bodies. Record the first skill it would load and compare against "Expected". Must be re-run after any description change.

| ID | Type | Request | Expected | Note |
|---|---|---|---|---|
| P1 | positive | The docs folder is bloated — three files repeat the same deploy steps. Compress them. | doc-compact | Compress redundancy across multiple docs |
| P2 | positive | A bunch of links in the docs index are broken — clean up the navigation. | doc-compact | Navigation/index repair |
| P3 | positive | CLAUDE.md is malformed — do a full cleanup of the whole project's docs. | doc-compact | Multi-doc audit + entry-file repair |
| N1 | negative | Write the cause of the error we just diagnosed into the troubleshooting doc. | doc-update | Everyday capture of a single new finding |
| N2 | negative | Only compress the project's AGENTS.md — leave every other doc untouched. | agents-md-edit | AGENTS.md-only edit |
| N3 | negative | This repo has no project docs yet — build a documentation set from scratch. | doc-init | Build coverage from zero |
