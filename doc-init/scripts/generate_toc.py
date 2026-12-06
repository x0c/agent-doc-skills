#!/usr/bin/env python3
"""
Generate or refresh a top anchored Markdown Table of Contents (GFM-compatible).

Shared utility under doc-init/scripts/ for doc-init, doc-compact and doc-update.

Modes:
  Explicit files (processes regardless of size unless --min-kb is specified):
    generate_toc.py docs/GUIDE.md docs/OTHER.md

  Project scan (scans docs/ and specs/ by default; skips archive/ and index files):
    generate_toc.py --root . --min-kb 25
    generate_toc.py --root . --min-kb 25 --check
    generate_toc.py --root . --min-kb 25 --dry-run

Idempotence and safety:
  - Uses paired <!-- toc:begin --> / <!-- toc:end --> markers for managed updates.
  - Preserves existing unmanaged TOCs (such as curated §0 tables) unless
    --replace-existing is explicitly passed.
  - Ignores YAML frontmatter, fenced code blocks and HTML comments when scanning
    headings; generates GitHub/github-slugger compatible anchors (CJK, symbols,
    connector punctuation and collision suffixes).
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any


TOC_BEGIN = "<!-- toc:begin -->"
TOC_END = "<!-- toc:end -->"
TOC_BEGIN_RE = re.compile(r"^\s*<!--\s*toc\s*:\s*begin\s*-->\s*$", re.I)
TOC_END_RE = re.compile(r"^\s*<!--\s*toc\s*:\s*end\s*-->\s*$", re.I)

ATX_HEADING_RE = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)(?:[ \t]+#+[ \t]*)?$")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")

TOC_HEADING_TITLE_RE = re.compile(
    r"^(?:"
    r"(?:§\s*0|0\.)\s*(?:目录索引|目录|contents|table of contents)\b.*"
    r"|(?:table of contents|contents|目录索引|目录)(?:\s*[\(（][^\)）]*[\)）])?"
    r")$",
    re.I,
)

# Keep in sync with doc_nav_lint.py / doc-compact audit.py.
PRUNE_DIR_NAMES = {
    "node_modules", "target", "build", "dist", "out",
    ".build", ".git", ".claude", ".stversions", "vendor",
    ".worktrees", "SourcePackages", "DerivedData", ".derivedData",
    "archive",
}
PRUNE_DIR_PREFIXES = (".build", ".derivedData")
SKIP_FILENAMES = {"AGENTS.md", "CLAUDE.md", "README.md"}


@dataclass(frozen=True)
class Heading:
    level: int
    raw_text: str
    line_index: int  # 0-based line index
    is_toc_heading: bool = False


class GithubSlugger:
    """Faithful github-slugger anchor generator."""

    def __init__(self) -> None:
        self._seen: set[str] = set()
        self._counts: dict[str, int] = {}

    @staticmethod
    def _slug_base(text: str) -> str:
        plain = strip_markdown_inline(text).strip().lower()
        out: list[str] = []
        for ch in plain:
            if ch == " ":
                out.append("-")
            elif ch == "-":
                out.append("-")
            else:
                cat = unicodedata.category(ch)
                # Keep Unicode letters (L*), marks (M*), numbers (N*), and connector punctuation (Pc, e.g. '_').
                if cat[0] in ("L", "M", "N") or cat == "Pc":
                    out.append(ch)
        return "".join(out)

    def slug(self, heading_text: str) -> str:
        base = self._slug_base(heading_text) or "section"
        candidate = base
        if candidate in self._seen:
            idx = self._counts.get(base, 0) + 1
            while f"{base}-{idx}" in self._seen:
                idx += 1
            self._counts[base] = idx
            candidate = f"{base}-{idx}"
        self._seen.add(candidate)
        return candidate


def _strip_links(text: str) -> str:
    # Images: ![alt](url) -> alt
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    # Inline links: [label](url) -> label
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    # Reference links: [label][ref] -> label
    text = re.sub(r"\[([^\]]+)\]\[[^\]]*\]", r"\1", text)
    return text


def strip_markdown_inline(text: str) -> str:
    """Reduce Markdown inline syntax to rendered plain text for slugging."""
    text = _strip_links(text)
    # Remove HTML tags such as <a id="..."></a> or <span>
    text = re.sub(r"<[^>]+>", "", text)
    # Strip inline code backticks while preserving inner text
    text = re.sub(r"(`+)(.+?)\1", r"\2", text)
    # Strip bold/strikethrough/italic markers without damaging snake_case identifiers
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"~~(.+?)~~", r"\1", text)
    text = re.sub(r"(?<!\w)__(.+?)__(?!\w)", r"\1", text)
    text = re.sub(r"\*([^*]+?)\*", r"\1", text)
    text = re.sub(r"(?<!\w)_([^_]+?)_(?!\w)", r"\1", text)
    # Unescape backslash-escaped ASCII punctuation
    text = re.sub(r"\\([!\"#$%&'()*+,\-./:;<=>?@\[\\\]^_`{|}~])", r"\1", text)
    text = html.unescape(text)
    return text


def format_toc_label(raw_text: str) -> str:
    """Clean heading text for use inside Markdown [label](#anchor)."""
    label = _strip_links(raw_text.strip())
    label = re.sub(r"<[^>]+>", "", label).strip()
    # Escape unescaped brackets outside inline code spans so [label](#slug) never breaks.
    parts = re.split(r"(`+[^`]*`+)", label)
    escaped_parts: list[str] = []
    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            escaped_parts.append(part)
        else:
            part = re.sub(r"(?<!\\)\[", r"\\[", part)
            part = re.sub(r"(?<!\\)\]", r"\\]", part)
            escaped_parts.append(part)
    return "".join(escaped_parts)


def is_toc_heading_title(raw_text: str) -> bool:
    plain = strip_markdown_inline(raw_text).strip()
    return bool(TOC_HEADING_TITLE_RE.match(plain))


def find_frontmatter_end(lines: list[str]) -> int:
    """Return first line index after YAML frontmatter, or 0 if none."""
    if not lines or lines[0].strip() != "---":
        return 0
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            return idx + 1
    return 0


def parse_document_structure(
    lines: list[str],
) -> tuple[list[Heading], tuple[int, int] | None, bool]:
    """Scan headings and optional <!-- toc:begin/end --> line bounds.

    Ignores YAML frontmatter, fenced code blocks and unrelated HTML comments.
    Returns (headings, bounds, unclosed_marker).
    """
    headings: list[Heading] = []
    toc_begin: int | None = None
    toc_end: int | None = None

    start_idx = find_frontmatter_end(lines)
    fence_char = ""
    fence_len = 0
    in_comment = False

    for idx in range(start_idx, len(lines)):
        line = lines[idx]
        stripped = line.strip()

        if fence_char:
            m = FENCE_RE.match(line)
            if m and m.group(1)[0] == fence_char and len(m.group(1)) >= fence_len and stripped == m.group(1):
                fence_char = ""
                fence_len = 0
            continue

        m_fence = FENCE_RE.match(line)
        if m_fence and not in_comment:
            fence_char = m_fence.group(1)[0]
            fence_len = len(m_fence.group(1))
            continue

        if not in_comment:
            if toc_begin is None and TOC_BEGIN_RE.match(line):
                toc_begin = idx
                continue
            if toc_begin is not None and toc_end is None and TOC_END_RE.match(line):
                toc_end = idx
                continue

        if in_comment:
            if "-->" in line:
                in_comment = False
            continue
        if "<!--" in line:
            if "-->" not in line[line.index("<!--") + 4:]:
                in_comment = True
            if stripped.startswith("<!--"):
                continue

        m_head = ATX_HEADING_RE.match(line)
        if m_head:
            level = len(m_head.group(1))
            raw = m_head.group(2).strip()
            headings.append(
                Heading(
                    level=level,
                    raw_text=raw,
                    line_index=idx,
                    is_toc_heading=is_toc_heading_title(raw),
                )
            )

    unclosed = toc_begin is not None and toc_end is None
    bounds = (toc_begin, toc_end) if (toc_begin is not None and toc_end is not None) else None
    return headings, bounds, unclosed


def render_toc_lines(
    headings: list[Heading],
    *,
    min_depth: int = 2,
    max_depth: int = 3,
    extra_toc_heading: str | None = None,
    extra_toc_insert_line: int | None = None,
) -> list[str]:
    """Generate GitHub-anchored bullet list lines for eligible headings."""
    slugger = GithubSlugger()
    emitted: list[tuple[int, str, str]] = []
    inserted_toc_slugged = False

    for h in headings:
        if (
            extra_toc_heading is not None
            and extra_toc_insert_line is not None
            and not inserted_toc_slugged
            and h.line_index >= extra_toc_insert_line
        ):
            slugger.slug(extra_toc_heading)
            inserted_toc_slugged = True

        slug = slugger.slug(h.raw_text)
        if h.is_toc_heading:
            continue
        if min_depth <= h.level <= max_depth:
            emitted.append((h.level, format_toc_label(h.raw_text), slug))

    if not emitted:
        return []

    base_level = min(level for level, _, _ in emitted)
    return [f"{'  ' * (level - base_level)}- [{label}](#{slug})" for level, label, slug in emitted]


def find_existing_unmanaged_toc(headings: list[Heading], lines: list[str]) -> tuple[Heading, int] | None:
    """Return (toc_heading, section_end_line_index) if a top-of-file TOC exists."""
    for idx, h in enumerate(headings):
        if h.line_index > 60:
            break
        if h.is_toc_heading:
            end_line = len(lines)
            for next_h in headings[idx + 1:]:
                if next_h.level <= h.level:
                    end_line = next_h.line_index
                    break
            return h, end_line
    return None


def find_broken_toc_anchors(
    headings: list[Heading],
    lines: list[str],
    toc_heading: Heading,
    section_end: int,
) -> list[str]:
    """Return any #anchor links inside an existing TOC section that do not match a heading."""
    slugger = GithubSlugger()
    valid_slugs = {slugger.slug(h.raw_text) for h in headings}
    section_text = "\n".join(lines[toc_heading.line_index + 1:section_end])
    broken: list[str] = []
    for m in re.finditer(r"\]\(#([^)\s]+)\)", section_text):
        anchor = m.group(1)
        if anchor not in valid_slugs and anchor not in broken:
            broken.append(anchor)
    return broken


def find_insert_line(headings: list[Heading], lines: list[str], min_depth: int) -> int:
    """Choose line index to insert a new TOC block (immediately before first H2)."""
    for h in headings:
        if h.level >= min_depth and not h.is_toc_heading:
            return h.line_index
    return find_frontmatter_end(lines)


def detect_newline(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def update_document_toc(
    text: str,
    *,
    min_depth: int = 2,
    max_depth: int = 3,
    min_headings: int = 1,
    title: str = "Table of Contents",
    replace_existing: bool = False,
) -> tuple[str, str, int]:
    """Compute updated document text and status.

    Returns (new_text, status, entry_count), where status is one of:
      - 'unchanged': managed TOC already up to date
      - 'updated': managed TOC block refreshed
      - 'inserted': new TOC section inserted
      - 'replaced': existing unmanaged TOC converted to managed block
      - 'skip-existing-toc': existing unmanaged TOC preserved
      - 'broken-existing-toc': existing unmanaged TOC has broken #anchor link(s)
      - 'skip-few-headings': fewer than min_headings eligible headings
    """
    newline = detect_newline(text)
    trailing_nl = text.endswith("\n")
    lines = text.splitlines()

    headings, bounds, unclosed = parse_document_structure(lines)

    if unclosed:
        return text, "error-unclosed-toc", 0

    if bounds is not None:
        begin_idx, end_idx = bounds
        inner_lines = lines[begin_idx + 1:end_idx]
        # Preserve an optional TOC heading if the user placed it inside the markers.
        leading_heading: list[str] = []
        non_empty = [ln for ln in inner_lines if ln.strip()]
        if non_empty:
            m_first = ATX_HEADING_RE.match(non_empty[0])
            if m_first and is_toc_heading_title(m_first.group(2)):
                leading_heading = [non_empty[0], ""]

        toc_entries = render_toc_lines(headings, min_depth=min_depth, max_depth=max_depth)
        if len(toc_entries) < min_headings:
            return text, "skip-few-headings", len(toc_entries)

        replacement = leading_heading + toc_entries
        if inner_lines == replacement:
            return text, "unchanged", len(toc_entries)

        new_lines = lines[:begin_idx + 1] + replacement + lines[end_idx:]
        new_text = newline.join(new_lines) + (newline if trailing_nl else "")
        return new_text, "updated", len(toc_entries)

    existing_toc = find_existing_unmanaged_toc(headings, lines)
    if existing_toc is not None:
        toc_heading, end_line = existing_toc
        if not replace_existing:
            toc_entries = render_toc_lines(headings, min_depth=min_depth, max_depth=max_depth)
            broken = find_broken_toc_anchors(headings, lines, toc_heading, end_line)
            if broken:
                return text, "broken-existing-toc", len(broken)
            return text, "skip-existing-toc", len(toc_entries)

        toc_entries = render_toc_lines(headings, min_depth=min_depth, max_depth=max_depth)
        if len(toc_entries) < min_headings:
            return text, "skip-few-headings", len(toc_entries)

        before = lines[:toc_heading.line_index + 1]
        after = lines[end_line:]
        while after and after[0].strip() == "":
            after = after[1:]

        block = ["", TOC_BEGIN, *toc_entries, TOC_END]
        if after:
            block.append("")
        new_lines = before + block + after
        new_text = newline.join(new_lines) + (newline if trailing_nl else "")
        status = "unchanged" if new_text == text else "replaced"
        return new_text, status, len(toc_entries)

    insert_at = find_insert_line(headings, lines, min_depth=min_depth)
    toc_entries = render_toc_lines(
        headings,
        min_depth=min_depth,
        max_depth=max_depth,
        extra_toc_heading=title,
        extra_toc_insert_line=insert_at,
    )
    if len(toc_entries) < min_headings:
        return text, "skip-few-headings", len(toc_entries)

    before = lines[:insert_at]
    after = lines[insert_at:]
    while before and before[-1].strip() == "":
        before.pop()
    while after and after[0].strip() == "":
        after.pop(0)

    toc_section = [f"## {title}", "", TOC_BEGIN, *toc_entries, TOC_END]
    new_lines: list[str] = []
    if before:
        new_lines.extend(before)
        new_lines.append("")
    new_lines.extend(toc_section)
    if after:
        new_lines.append("")
        new_lines.extend(after)

    new_text = newline.join(new_lines) + (newline if trailing_nl else "")
    return new_text, "inserted", len(toc_entries)


def should_prune(path: Path, root: Path) -> bool:
    try:
        parts = path.relative_to(root).parts
    except ValueError:
        parts = path.parts
    for part in parts:
        if part in PRUNE_DIR_NAMES:
            return True
        for prefix in PRUNE_DIR_PREFIXES:
            if part == prefix or part.startswith(prefix + "-") or (
                part.startswith(prefix) and len(part) > len(prefix)
            ):
                return True
    return False


def discover_target_files(root: Path, *, all_md: bool, min_kb: float) -> list[Path]:
    candidates: list[Path] = []
    if all_md:
        scan_dirs = [root]
    else:
        scan_dirs = [root / sub for sub in ("docs", "specs") if (root / sub).exists()]

    min_bytes = int(min_kb * 1024)
    seen: set[Path] = set()
    for base in scan_dirs:
        for p in sorted(base.rglob("*.md")):
            if not p.is_file() or p in seen:
                continue
            if should_prune(p, root):
                continue
            if p.name in SKIP_FILENAMES or p.name.endswith("_INDEX.md"):
                continue
            if p.stat().st_size < min_bytes:
                continue
            seen.add(p)
            candidates.append(p)
    return candidates


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate or refresh top anchored Markdown TOCs (GFM-compatible)."
    )
    parser.add_argument("files", nargs="*", help="Explicit Markdown files to process")
    parser.add_argument("--root", help="Project root to scan (defaults to docs/ and specs/)")
    parser.add_argument("--all-md", action="store_true", help="With --root, scan all .md files instead of only docs/ and specs/")
    parser.add_argument("--min-kb", type=float, default=None, help="Minimum file size in KB (default: 25 with --root, 0 with explicit files)")
    parser.add_argument("--min-depth", type=int, default=2, help="Minimum heading level (default: 2)")
    parser.add_argument("--max-depth", type=int, default=3, help="Maximum heading level (default: 3)")
    parser.add_argument("--min-headings", type=int, default=1, help="Skip docs with fewer than N eligible headings (default: 1)")
    parser.add_argument("--title", default="Table of Contents", help="Heading text for newly inserted TOC (default: Table of Contents)")
    parser.add_argument("--replace-existing", action="store_true", help="Convert an existing unmanaged top TOC into a managed block")
    parser.add_argument("--check", action="store_true", help="Check mode: do not write; exit 1 if any file needs insert/update")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without writing files")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Output format (default: text)")
    args = parser.parse_args(argv)

    if not args.files and not args.root:
        parser.error("provide one or more file paths or --root DIR")
    if args.min_depth < 1 or args.max_depth < args.min_depth or args.max_depth > 6:
        parser.error("invalid heading depth range (require 1 <= min-depth <= max-depth <= 6)")

    targets: list[Path] = []
    base_root: Path | None = None
    if args.root:
        base_root = Path(args.root).expanduser().resolve()
        if not base_root.is_dir():
            print(f"error: root directory does not exist: {base_root}", file=sys.stderr)
            return 2
        min_kb = 25.0 if args.min_kb is None else args.min_kb
        targets.extend(discover_target_files(base_root, all_md=args.all_md, min_kb=min_kb))

    if args.files:
        min_bytes = int((0.0 if args.min_kb is None else args.min_kb) * 1024)
        for raw in args.files:
            p = Path(raw).expanduser().resolve()
            if not p.is_file():
                print(f"error: file not found: {raw}", file=sys.stderr)
                return 2
            if p.stat().st_size >= min_bytes and p not in targets:
                targets.append(p)

    records: list[dict[str, Any]] = []
    needs_change = 0
    errors = 0
    for path in targets:
        original = path.read_text(encoding="utf-8", errors="replace")
        new_text, status, entry_count = update_document_toc(
            original,
            min_depth=args.min_depth,
            max_depth=args.max_depth,
            min_headings=args.min_headings,
            title=args.title,
            replace_existing=args.replace_existing,
        )
        if status.startswith("error-"):
            errors += 1
        changed = status in ("inserted", "updated", "replaced")
        if changed or status == "broken-existing-toc":
            needs_change += 1
            if changed and not args.check and not args.dry_run:
                path.write_text(new_text, encoding="utf-8")

        display_path = (
            path.relative_to(base_root).as_posix()
            if base_root is not None and path.is_relative_to(base_root)
            else str(path)
        )
        records.append(
            {
                "path": display_path,
                "status": status,
                "entries": entry_count,
                "size_kb": round(path.stat().st_size / 1024, 1),
                "written": bool(changed and not args.check and not args.dry_run),
            }
        )

    if args.format == "json":
        payload = {
            "mode": "check" if args.check else ("dry-run" if args.dry_run else "write"),
            "total": len(records),
            "needs_change": needs_change,
            "errors": errors,
            "files": records,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for r in records:
            tag = r["status"]
            if args.check and r["status"] in ("inserted", "updated", "replaced"):
                tag = f"needs-{r['status']}"
            elif args.dry_run and r["status"] in ("inserted", "updated", "replaced"):
                tag = f"would-{r['status']}"
            unit = "broken anchors" if r["status"] == "broken-existing-toc" else "entries"
            print(f"[{tag}] {r['path']} ({r['size_kb']} KB, {r['entries']} {unit})")
        print(f"summary: scanned={len(records)} changed_or_pending={needs_change} errors={errors}")

    if errors > 0:
        return 2
    if args.check and needs_change > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
