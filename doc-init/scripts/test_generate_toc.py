#!/usr/bin/env python3
"""Unit tests for generate_toc.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import generate_toc as toc  # noqa: E402


class SluggerTests(unittest.TestCase):
    def test_gfm_unicode_punctuation_and_double_hyphens(self) -> None:
        slugger = toc.GithubSlugger()
        self.assertEqual(slugger.slug("核心原则"), "核心原则")
        self.assertEqual(
            slugger.slug("Reference selection before UI edits"),
            "reference-selection-before-ui-edits",
        )
        self.assertEqual(slugger.slug("C++ & Rust"), "c--rust")
        self.assertEqual(
            slugger.slug("1.5 家庭网关 / 路由器（OpenClash 透明代理）"),
            "15-家庭网关--路由器openclash-透明代理",
        )
        self.assertEqual(
            slugger.slug("1.7 机队实测基线（2026-11-16，全部为当日实测）"),
            "17-机队实测基线2026-11-16全部为当日实测",
        )
        self.assertEqual(slugger.slug("§1 Business background"), "1-business-background")
        self.assertEqual(slugger.slug("`snake_case_name` and **bold**"), "snake_case_name-and-bold")

    def test_duplicate_collision_while_loop(self) -> None:
        slugger = toc.GithubSlugger()
        self.assertEqual(slugger.slug("Setup"), "setup")
        self.assertEqual(slugger.slug("Setup 1"), "setup-1")
        self.assertEqual(slugger.slug("Setup"), "setup-2")
        self.assertEqual(slugger.slug("Setup"), "setup-3")

    def test_link_and_html_stripping(self) -> None:
        slugger = toc.GithubSlugger()
        self.assertEqual(
            slugger.slug('See [Guide](https://example.com) <span id="x">Now</span>'),
            "see-guide-now",
        )
        self.assertEqual(
            toc.format_toc_label("See [Guide](https://example.com) `[ok]`"),
            "See Guide `[ok]`",
        )


class UpdateTocTests(unittest.TestCase):
    def test_insert_after_frontmatter_and_intro_idempotent(self) -> None:
        src = (
            "---\n"
            "title: Sample\n"
            "---\n\n"
            "# Sample Guide\n\n"
            "Intro paragraph explaining scope.\n\n"
            "## First Section\n\n"
            "```markdown\n"
            "## Heading Inside Fence\n"
            "```\n\n"
            "### Sub Topic\n\n"
            "<!--\n"
            "## Heading Inside Comment\n"
            "-->\n\n"
            "## Second Section\n"
        )
        updated, status, count = toc.update_document_toc(src)
        self.assertEqual(status, "inserted")
        self.assertEqual(count, 3)
        self.assertIn("## Table of Contents\n\n<!-- toc:begin -->\n", updated)
        self.assertIn("- [First Section](#first-section)\n", updated)
        self.assertIn("  - [Sub Topic](#sub-topic)\n", updated)
        self.assertIn("- [Second Section](#second-section)\n", updated)
        self.assertNotIn("Heading Inside Fence", updated.split("<!-- toc:end -->")[0])
        self.assertNotIn("Heading Inside Comment", updated.split("<!-- toc:end -->")[0])

        # Second pass is strictly idempotent.
        again, status2, count2 = toc.update_document_toc(updated)
        self.assertEqual(status2, "unchanged")
        self.assertEqual(count2, 3)
        self.assertEqual(again, updated)

    def test_refresh_managed_block_preserves_custom_heading(self) -> None:
        src = (
            "# 文档标题\n\n"
            "## 目录\n\n"
            "<!-- toc:begin -->\n"
            "- [旧标题](#旧标题)\n"
            "<!-- toc:end -->\n\n"
            "## 新标题一\n\n"
            "## 新标题二\n"
        )
        updated, status, count = toc.update_document_toc(src)
        self.assertEqual(status, "updated")
        self.assertEqual(count, 2)
        self.assertIn("## 目录\n\n<!-- toc:begin -->\n- [新标题一](#新标题一)\n- [新标题二](#新标题二)\n<!-- toc:end -->", updated)

    def test_preserve_existing_unmanaged_toc_by_default(self) -> None:
        src = (
            "# Infra KB\n\n"
            "## §0 目录索引\n\n"
            "| § | 内容 |\n"
            "|---|---|\n"
            "| §1 | 节点拓扑 |\n\n"
            "## §1 节点拓扑\n\n"
            "## §2 备份策略\n"
        )
        same, status, _ = toc.update_document_toc(src)
        self.assertEqual(status, "skip-existing-toc")
        self.assertEqual(same, src)

        replaced, status_rep, count_rep = toc.update_document_toc(src, replace_existing=True)
        self.assertEqual(status_rep, "replaced")
        self.assertEqual(count_rep, 2)
        self.assertIn("## §0 目录索引\n\n<!-- toc:begin -->\n- [§1 节点拓扑](#1-节点拓扑)\n- [§2 备份策略](#2-备份策略)\n<!-- toc:end -->", replaced)

    def test_h1_collision_reflected_in_h2_anchor(self) -> None:
        src = (
            "# Overview\n\n"
            "## Overview\n\n"
            "## Details\n"
        )
        updated, status, count = toc.update_document_toc(src)
        self.assertEqual(status, "inserted")
        self.assertEqual(count, 2)
        self.assertIn("- [Overview](#overview-1)\n", updated)
        self.assertIn("- [Details](#details)\n", updated)

    def test_preserves_crlf_line_endings(self) -> None:
        src = "# Title\r\n\r\n## One\r\n\r\n## Two\r\n"
        updated, status, _ = toc.update_document_toc(src)
        self.assertEqual(status, "inserted")
        self.assertNotIn("\n", updated.replace("\r\n", ""))

    def test_unclosed_toc_marker_reports_error(self) -> None:
        src = "# Title\n\n<!-- toc:begin -->\n- [One](#one)\n\n## One\n\n## Two\n"
        same, status, count = toc.update_document_toc(src)
        self.assertEqual(status, "error-unclosed-toc")
        self.assertEqual(count, 0)
        self.assertEqual(same, src)

    def test_broken_unmanaged_toc_anchor_flagged_until_replaced(self) -> None:
        src = (
            "# Guide\n\n"
            "## Table of Contents\n\n"
            "- [Cutover & Invariants](#cutover-invariants)\n"
            "- [Details](#details)\n\n"
            "## Cutover & Invariants\n\n"
            "## Details\n"
        )
        same, status, broken_count = toc.update_document_toc(src)
        self.assertEqual(status, "broken-existing-toc")
        self.assertEqual(broken_count, 1)
        self.assertEqual(same, src)

        fixed, status2, count2 = toc.update_document_toc(src, replace_existing=True)
        self.assertEqual(status2, "replaced")
        self.assertEqual(count2, 2)
        self.assertIn("- [Cutover & Invariants](#cutover--invariants)\n", fixed)

    def test_cli_root_scan_check_and_write(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs" / "archive").mkdir(parents=True)
            big_body = "x" * 26000
            big_doc = root / "docs" / "BIG_GUIDE.md"
            big_doc.write_text(
                f"# Big Guide\n\n## Alpha\n\n{big_body}\n",
                encoding="utf-8",
            )
            small_doc = root / "docs" / "SMALL_GUIDE.md"
            small_doc.write_text("# Small\n\n## A\n\n## B\n", encoding="utf-8")
            archived_doc = root / "docs" / "archive" / "OLD_BIG.md"
            archived_doc.write_text(f"# Old\n\n## A\n\n{big_body}\n\n## B\n", encoding="utf-8")
            idx_doc = root / "docs" / "FOO_INDEX.md"
            idx_doc.write_text(f"# Index\n\n## A\n\n{big_body}\n\n## B\n", encoding="utf-8")

            script = str(SCRIPT_DIR / "generate_toc.py")
            # Check mode detects BIG_GUIDE.md and exits 1
            res_check = subprocess.run(
                [sys.executable, script, "--root", str(root), "--min-kb", "25", "--check", "--format", "json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_check.returncode, 1)
            data = json.loads(res_check.stdout)
            self.assertEqual(data["total"], 1)
            self.assertEqual(data["needs_change"], 1)
            self.assertEqual(data["files"][0]["path"], "docs/BIG_GUIDE.md")

            # Write mode updates BIG_GUIDE.md only
            res_write = subprocess.run(
                [sys.executable, script, "--root", str(root), "--min-kb", "25"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_write.returncode, 0)
            self.assertIn("<!-- toc:begin -->\n- [Alpha](#alpha)\n<!-- toc:end -->", big_doc.read_text(encoding="utf-8"))
            self.assertNotIn("<!-- toc:begin -->", small_doc.read_text(encoding="utf-8"))
            self.assertNotIn("<!-- toc:begin -->", archived_doc.read_text(encoding="utf-8"))
            self.assertNotIn("<!-- toc:begin -->", idx_doc.read_text(encoding="utf-8"))

            # Subsequent check mode exits 0
            res_clean = subprocess.run(
                [sys.executable, script, "--root", str(root), "--min-kb", "25", "--check"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_clean.returncode, 0)


if __name__ == "__main__":
    unittest.main()
