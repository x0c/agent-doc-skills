#!/usr/bin/env python3
"""
Insert the Project Documentation Management standard into the real global AI
instruction file, with version detection and automatic upgrade.

Usage: python3 insert_doc_governance.py <real-path>

Idempotent behavior:
- If the file already has the current version → skip.
- If the file has an older version (or an unversioned old section) → replace with the new version.
- If there is no Project Documentation Management section → insert.

New-install position (upgrades replace the existing section in place):
1) Before "## 附：外部托管区块" (agentsync canonical Chinese marker)
2) Before agentsync:begin / external-managed markers
3) Before the first @ reference line (@RTK.md, etc.)
4) Append at end of file

Version upgrades: after changing STANDARD, bump CURRENT_VERSION by 1;
the next doc-init run will detect and upgrade already-deployed older versions.
"""

import sys
import re

CURRENT_VERSION = 23

# Heading used in the injectable STANDARD (English for open-source inject).
SECTION_TITLE = "Project Documentation Management"
# Legacy Chinese heading still present in older deployments; must be removable on upgrade.
LEGACY_SECTION_TITLE = "项目文档管理"

STANDARD = f"""## {SECTION_TITLE}
<!-- doc-governance-version: {CURRENT_VERSION} -->

This preset owns documentation capture, placement, navigation, compaction and verification; maintain its source in `doc-init` (detailed procedures live in the four doc skills, not here).

- **Entry & ownership:** Root `AGENTS.md` is the sole top-level entry (`CLAUDE.md` is `@AGENTS.md`); link declared stack standards near the top and keep long-lived docs reachable within 2 hops. Keep one authoritative home per fact/rule/mechanism (global rules in global `AGENTS.md`, product behavior in project `docs/`, reusable procedures in skills, cross-project platform facts in declared shared guides).
- **Record-first & incremental capture (`doc-update`):** Draft adopted durable requirements, corrections and user-visible bug-fix behavior in the owning doc before editing code; persist reusable Q&A findings at closure. Update current-state sections directly rather than appending chronological diaries; flag `doc-compact` when a doc exceeds 25 KB without a TOC or an index row/table bloats.
- **Root & index hygiene (`agents-md-edit`):** Route deliberate `AGENTS.md` and `*_INDEX.md` edits through `agents-md-edit`. Add one shared instruction to the `AGENTS.md` document navigation to read relevant documents before governed decisions. Describe the document's actual content precisely and concisely (target ≤ 200 chars/row, no trigger lists or duplicated policy), and register each doc in one primary index (use inline pointers for cross-domain routes).
- **Compaction & verification (`doc-compact`):** Separate current state from history (`archive/`) on large KBs, add anchored TOCs to docs > 25 KB, partition oversized troubleshooting indexes and prune orphans. Re-read changes and run shared `doc_nav_lint.py` / `audit.py` to verify links, tables and behavior; report changed paths and remaining limits.
"""

VERSION_RE = re.compile(r"<!--\s*doc-governance-version:\s*(\d+)\s*-->")
def _section_bounds(content: str) -> tuple[int, int] | None:
    """Find the real managed section, ignoring headings inside fenced examples."""
    start = None
    offset = 0
    fence = None
    for line in content.splitlines(keepends=True):
        stripped = line.strip()
        marker = re.match(r"^(`{3,}|~{3,})", stripped)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence) and stripped == token:
                fence = None
        elif fence is None:
            if start is not None and re.match(r"<!--\s*(?:agentsync:begin\b|[\w:-]+:(?:begin|start)\b)", stripped):
                return start, offset
            heading = re.match(r"^(#{1,2})[ \t]+(.+?)\s*$", line)
            if heading:
                title = heading.group(2).rstrip("#").rstrip()
                if start is not None:
                    return start, offset
                if heading.group(1) == "##" and title in (SECTION_TITLE, LEGACY_SECTION_TITLE):
                    start = offset
        offset += len(line)
    return (start, len(content)) if start is not None else None


def _get_installed_version(content: str) -> int | None:
    bounds = _section_bounds(content)
    if bounds is None:
        return None
    m = VERSION_RE.search(content[bounds[0]:bounds[1]])
    return int(m.group(1)) if m else None


def _has_section(content: str) -> bool:
    return _section_bounds(content) is not None


def _remove_section(content: str) -> str:
    bounds = _section_bounds(content)
    return content[:bounds[0]] + content[bounds[1]:] if bounds else content


def insert(path: str) -> None:
    with open(path, "r", encoding="utf-8", newline="") as f:
        content = f.read()

    installed = _get_installed_version(content)

    if installed is not None and installed >= CURRENT_VERSION:
        print(f"[skip] {SECTION_TITLE} already latest (v{installed}): {path}")
        return

    if _has_section(content):
        if installed is None:
            print(
                f"[upgrade] Unversioned old section detected; replacing with v{CURRENT_VERSION}: {path}"
            )
        else:
            print(f"[upgrade] v{installed} → v{CURRENT_VERSION}: {path}")
        bounds = _section_bounds(content)
        assert bounds is not None
        # Replace in place so surrounding user rules and external blocks are unchanged.
        old = content[bounds[0]:bounds[1]]
        trailing = old[len(old.rstrip("\r\n")):]
        new_content = content[:bounds[0]] + STANDARD.rstrip("\n") + trailing + content[bounds[1]:]
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(new_content)
        print(f"[done] Wrote successfully: {path}")
        return
    else:
        print(f"[added] Inserting {SECTION_TITLE} v{CURRENT_VERSION}: {path}")

    # Insert position (priority order):
    # 1) Before "## 附：外部托管区块" (agentsync canonical Chinese marker)
    # 2) Before agentsync:begin / external-managed markers
    # 3) Before the first @ reference line (@RTK.md, etc.)
    # 4) End of file
    insert_pos = None
    for pat in (
        r"\n## 附：外部托管区块\b",
        r"\n<!--\s*agentsync:begin",
        r"\n(@\S+.*)",
    ):
        m = re.search(pat, content)
        if m:
            insert_pos = m.start()
            break
    if insert_pos is not None:
        before = content[:insert_pos]
        after = content[insert_pos:]
        new_content = (
            before.rstrip("\n") + "\n\n" + STANDARD.rstrip("\n") + "\n\n" + after.lstrip("\n")
        )
    else:
        new_content = content.rstrip("\n") + "\n\n" + STANDARD.rstrip("\n") + "\n"

    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(new_content)

    print(f"[done] Wrote successfully: {path}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(
            f"Usage: python3 {sys.argv[0]} <real path of AI instruction file>",
            file=sys.stderr,
        )
        sys.exit(1)
    insert(sys.argv[1])
