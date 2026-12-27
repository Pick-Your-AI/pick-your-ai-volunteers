import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate import broken_local_links, markdown_pages  # noqa: E402


class LocalLinkCheckTest(unittest.TestCase):
    def test_checks_markdown_outside_docs(self):
        pages = {page.relative_to(ROOT).as_posix() for page in markdown_pages()}
        for name in ["README.md", "docs/model.md", "opportunities/ces-2027-role-brief.md",
                     "AGENTS.md", "assets/PROMPTS.md", ".github/pull_request_template.md"]:
            with self.subTest(name=name):
                self.assertIn(name, pages)

    def test_reports_broken_relative_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "opportunities" / "brief.md"
            page.parent.mkdir()
            (Path(tmp) / "docs").mkdir()
            (Path(tmp) / "docs" / "model.md").write_text("# Model\n", encoding="utf-8")
            page.write_text("[ok](../docs/model.md#x) [gone](../docs/renamed.md) [web](https://example.invalid) [here](#top)\n",
                            encoding="utf-8")
            self.assertEqual(broken_local_links([page], Path(tmp)), ["opportunities/brief.md: ../docs/renamed.md"])

    def test_same_named_pages_are_told_apart(self):
        with tempfile.TemporaryDirectory() as tmp:
            pages = []
            for folder in ("a", "b"):
                page = Path(tmp) / folder / "README.md"
                page.parent.mkdir()
                page.write_text("[gone](missing.md)\n", encoding="utf-8")
                pages.append(page)
            self.assertEqual(broken_local_links(pages, Path(tmp)),
                             ["a/README.md: missing.md", "b/README.md: missing.md"])

    def test_page_listing_follows_the_root_argument_not_the_cwd(self):
        old = Path.cwd()
        try:
            os.chdir(ROOT / "docs")
            pages = {page.relative_to(ROOT).as_posix() for page in markdown_pages(ROOT)}
        finally:
            os.chdir(old)
        self.assertIn("README.md", pages)

    def test_finds_the_links_github_renders_and_no_others(self):
        samples = {
            "code spans": ("`[sample](gone.md)`, ``[sample](gone.md) ` `` and `[sample](\ngone.md)`", []),
            "fenced code": ("````md\n```\n[sample](gone.md)\n```\n````", []),
            "fenced code in a quote": ("> ~~~\n> [sample](gone.md)\n\n[gone](gone.md)", ["gone.md"]),
            "indented code": ("Text\n\n    [sample](gone.md)\n\n1. Step\n\n      [gone](gone.md)", ["gone.md"]),
            "comment": ("<!-- [sample](gone.md) -->", []),
            "line after a tag that stands alone": ('<img src="x.png">\n[sample](gone.md)', []),
            "backtick in a link title": ('[ok](README.md "see `") and [gone](gone.md) and `code`.', ["gone.md"]),
            "backtick in a definition": ('[ref]: https://example.org "`"\n[gone](gone.md) and `code`.', ["gone.md"]),
            "backtick in the heading above": ("# Heading `\n[gone](gone.md) `", ["gone.md"]),
            "backticks in two table cells": ("| a | b |\n| - | - |\n| ` | [gone](gone.md) ` |", ["gone.md"]),
            "escaped backticks": ("\\`[gone](gone.md)\\`", ["gone.md"]),
            "code as link text, and an unusual name": ("[`gone`](<gone é.md>)", ["gone é.md"]),
            "title over two lines": ('[gone](gone.md "one\ntwo")', ["gone.md"]),
            "image inside a link": ("[![gone](gone.png)](gone.md)", ["gone.md", "gone.png"]),
            "reference link": ("[gone][ref]\n\n[ref]: gone.md", ["gone.md"]),
            "footnotes": ("One[^1], two[^2]\n\n[^1]: Word\n[^2]: [gone](gone.md)", ["gone.md"]),
        }
        for name, (text, expected) in samples.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                page = Path(tmp) / "README.md"
                page.write_text(text + "\n", encoding="utf-8")
                self.assertEqual(broken_local_links([page], Path(tmp)), [f"README.md: {target}" for target in expected])

    def test_accepts_other_ways_to_write_a_working_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "README.md"
            (Path(tmp) / "docs").mkdir()
            (Path(tmp) / "docs" / "note (1).md").write_text("# Note\n", encoding="utf-8")
            page.write_text(
                '[a](<docs/note (1).md>) [b](docs/note%20(1).md "Title") [c](./docs/../docs/note%20\\(1\\).md?plain=1#L3) [d](docs/)\n'
                "[mail](mailto:ops@example.org) [phone](tel:+15550100) [web](HTTPS://example.invalid/a_(b)) [web](//example.invalid/guide) "
                "[here](?plain=1#L3)\n",
                encoding="utf-8")
            self.assertEqual(broken_local_links([page], Path(tmp)), [])

    def test_links_may_not_leave_the_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            for name in ("outside.txt", "repo-evil/x.txt", "repo/README.md", "repo/docs/guide.md"):
                (Path(tmp) / name).parent.mkdir(parents=True, exist_ok=True)
                (Path(tmp) / name).write_text("", encoding="utf-8")
            page = root / "docs" / "guide.md"
            targets = [
                "../../outside.txt", "../../repo-evil/x.txt",
                "../../repo/README.md", "../../REPO/README.md",  # out and back in: only works in a folder called "repo"
                "%2e%2e/%2E%2E/outside.txt", "..%2f..%2Foutside.txt",
                f"{Path(tmp).as_posix()}/outside.txt", f"{root.as_posix()}/README.md",
                "C:/../../README.md", "c:/../guide.md", "file:///../../README.md", "FILE:/../guide.md",
                "gone%00.md", "x" * 300,  # names no file can have
            ]
            page.write_text("[ok](../README.md)\n" + "\n".join(f"[x]({target})" for target in targets), encoding="utf-8")
            self.assertEqual(broken_local_links([page], root), [f"docs/guide.md: {target}" for target in targets])

    def test_symlinks_may_not_leave_the_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            (Path(tmp) / "outside").mkdir()
            (Path(tmp) / "outside" / "x.txt").write_text("", encoding="utf-8")
            page = root / "README.md"
            page.write_text("[ok](inside.md) [a](outside.txt) [b](folder/x.txt) [c](loop.md) [d](dangling.md)\n", encoding="utf-8")
            try:
                (root / "inside.md").symlink_to(page)
                (root / "outside.txt").symlink_to(Path(tmp) / "outside" / "x.txt")
                (root / "folder").symlink_to(Path(tmp) / "outside", target_is_directory=True)
                (root / "loop.md").symlink_to(root / "loop.md")
                (root / "dangling.md").symlink_to(root / "gone.md")
            except OSError as error:
                self.skipTest(f"symlinks are not available: {error}")
            self.assertEqual(broken_local_links([page], root), [
                "README.md: outside.txt", "README.md: folder/x.txt", "README.md: loop.md", "README.md: dangling.md"])


if __name__ == "__main__":
    unittest.main()
