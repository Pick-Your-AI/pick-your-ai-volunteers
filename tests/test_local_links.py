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

    def test_rejects_repo_escape_traversal_and_sibling_prefix_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "repo"
            sibling = base / "repo-evil"
            (root / "docs").mkdir(parents=True)
            sibling.mkdir()
            outside = base / "outside.txt"
            outside.write_text("secret\n", encoding="utf-8")
            (sibling / "x.txt").write_text("evil\n", encoding="utf-8")
            (root / "docs" / "model.md").write_text("# Model\n", encoding="utf-8")

            readme = root / "README.md"
            readme.write_text(
                f"[ok](docs/model.md)\n"
                f"[escape](../outside.txt)\n"
                f"[sibling](../repo-evil/x.txt)\n"
                f"[reenter](../repo/README.md)\n"
                f"[absolute]({outside.as_posix()})\n",
                encoding="utf-8",
            )
            nested = root / "docs" / "guide.md"
            nested.write_text(
                "[ok](../README.md)\n"
                "[deep-escape](../../outside.txt)\n"
                "[deep-sibling](../../repo-evil/x.txt)\n",
                encoding="utf-8",
            )

            self.assertEqual(
                broken_local_links([readme, nested], root),
                [
                    "README.md: ../outside.txt",
                    "README.md: ../repo-evil/x.txt",
                    "README.md: ../repo/README.md",
                    f"README.md: {outside.as_posix()}",
                    "docs/guide.md: ../../outside.txt",
                    "docs/guide.md: ../../repo-evil/x.txt",
                ],
            )

    def test_rejects_symlinks_escaping_repo_but_allows_internal_symlinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "repo"
            sibling = base / "repo-evil"
            (root / "docs").mkdir(parents=True)
            sibling.mkdir()
            outside = base / "outside.txt"
            outside.write_text("secret\n", encoding="utf-8")
            (sibling / "x.txt").write_text("evil\n", encoding="utf-8")
            internal_target = root / "docs" / "model.md"
            internal_target.write_text("# Model\n", encoding="utf-8")

            try:
                (root / "escape-link.md").symlink_to(outside)
                (root / "evil-dir").symlink_to(sibling, target_is_directory=True)
                (root / "alias.md").symlink_to(internal_target)
                (root / "loop.md").symlink_to(root / "loop.md")
            except OSError as exc:
                self.skipTest(f"symlinks unavailable: {exc}")

            page = root / "README.md"
            page.write_text(
                "[internal](alias.md)\n"
                "[outside-link](escape-link.md)\n"
                "[dir-escape](evil-dir/x.txt)\n"
                "[loop](loop.md)\n",
                encoding="utf-8",
            )

            self.assertEqual(
                broken_local_links([page], root),
                [
                    "README.md: escape-link.md",
                    "README.md: evil-dir/x.txt",
                    "README.md: loop.md",
                ],
            )

    def test_skips_nonlocal_uri_schemes_and_rejects_file_or_drive_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            page = root / "README.md"
            page.write_text(
                "[mail](mailto:ops@example.org)\n"
                "[mail-upper](MAILTO:ops@example.org?subject=Volunteer)\n"
                "[mail-angle](<mailto:ops@example.org>)\n"
                "[phone](tel:+1-555-0100)\n"
                "[https](https://example.invalid/wiki/AI_(disambiguation))\n"
                "[http](http://example.invalid)\n"
                "[data](data:text/plain;base64,SGVsbG8=)\n"
                "[file-uri](file:///etc/passwd)\n"
                "[drive](C:/Windows/win.ini)\n",
                encoding="utf-8",
            )
            self.assertEqual(
                broken_local_links([page], root),
                [
                    "README.md: file:///etc/passwd",
                    "README.md: C:/Windows/win.ini",
                ],
            )

    def test_rejects_drive_file_uri_and_unc_targets_even_when_target_file_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            (root / "file-guide.md").write_text("# File Guide\n", encoding="utf-8")
            readme = root / "README.md"
            readme.write_text(
                "[ok](README.md)\n"
                "[ok-file-prefix](file-guide.md)\n"
                "[drive-dotdot](C:/../README.md)\n"
                "[file-dotdot](file:///../README.md)\n"
                "[file-upper-dotdot](FILE:///../README.md)\n"
                "[drive-backslash](c:\\..\\README.md)\n"
                "[protocol-relative](//evil.example/README.md)\n"
                "[unc-backslash](\\\\evil.example\\share\\README.md)\n",
                encoding="utf-8",
            )
            nested = root / "docs" / "guide.md"
            nested.write_text(
                "[ok](../README.md)\n"
                "[nested-drive](C:/../../README.md)\n"
                "[nested-file](file:///../../README.md)\n"
                "[nested-file-host](file://localhost/../../../README.md)\n",
                encoding="utf-8",
            )
            self.assertEqual(
                broken_local_links([readme, nested], root),
                [
                    "README.md: C:/../README.md",
                    "README.md: file:///../README.md",
                    "README.md: FILE:///../README.md",
                    "README.md: c:\\..\\README.md",
                    "README.md: //evil.example/README.md",
                    "README.md: \\\\evil.example\\share\\README.md",
                    "docs/guide.md: C:/../../README.md",
                    "docs/guide.md: file:///../../README.md",
                    "docs/guide.md: file://localhost/../../../README.md",
                ],
            )

    def test_ignores_inline_code_spans_while_checking_real_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "ok.md").write_text("# OK\n", encoding="utf-8")
            page = root / "README.md"
            page.write_text(
                "Single `[code](missing1.md)` and double `` `[code](missing2.md)` ``.\n"
                "Triple ```[code](missing3.md)``` and backslash `[code](missing4.md)\\`.\n"
                "Escaped backslash before code: \\\\`[code](missing5.md)`.\n"
                "Multiline inline `[code](\nmissing6.md)` and real [ok](ok.md) and [broken](real-missing.md).\n\n"
                "Stray unmatched ` in an earlier paragraph.\n\n"
                "Next paragraph has [after-stray](still-broken.md) and `[ignored](missing7.md)`.\n"
                "Code link text still checks target: [`ok.md`](ok.md) and [`gone.md`](gone.md).\n"
                "Escaped backticks do not hide links: \\`[escaped](escaped-missing.md)\\`.\n",
                encoding="utf-8",
            )
            self.assertEqual(
                broken_local_links([page], root),
                [
                    "README.md: real-missing.md",
                    "README.md: still-broken.md",
                    "README.md: gone.md",
                    "README.md: escaped-missing.md",
                ],
            )

    def test_ignores_fenced_code_blocks_and_checks_links_outside(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            page = root / "README.md"
            page.write_text(
                "```md\n"
                "[in-backtick-fence](missing1.md)\n"
                "``` not-a-closing-fence\n"
                "[still-in-backtick-fence](missing2.md)\n"
                "```\n\n"
                "~~~md\n"
                "[in-tilde-fence](missing3.md)\n"
                "~~~\n\n"
                "````md\n"
                "```\n"
                "[in-four-backtick-fence](missing4.md)\n"
                "```\n"
                "````\n\n"
                "> ```md\n"
                "> [in-quoted-fence](missing5.md)\n"
                "> ```\n\n"
                "> ```md\n"
                "> [unclosed-quoted-fence](missing6.md)\n\n"
                "[outside-after-quote](real-broken.md)\n",
                encoding="utf-8",
            )
            self.assertEqual(
                broken_local_links([page], root),
                ["README.md: real-broken.md"],
            )

    def test_supports_titles_angle_brackets_queries_and_balanced_parens(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "repo"
            (root / "docs").mkdir(parents=True)
            (base / "outside.txt").write_text("secret\n", encoding="utf-8")
            (root / "docs" / "model.md").write_text("# Model\n", encoding="utf-8")
            (root / "docs" / "note(1).md").write_text("# Note\n", encoding="utf-8")
            page = root / "README.md"
            page.write_text(
                '[titled](docs/model.md "Model docs")\n'
                "[angled](<docs/model.md>)\n"
                "[query](docs/model.md?raw=1#section)\n"
                "[parens](docs/note(1).md)\n"
                '[escape-titled](../outside.txt "Title")\n'
                "[escape-angled](<../outside.txt>)\n"
                "[query-only](?only=1)\n",
                encoding="utf-8",
            )
            self.assertEqual(
                broken_local_links([page], root),
                [
                    "README.md: ../outside.txt",
                    "README.md: ../outside.txt",
                    "README.md: ?only=1",
                ],
            )

    def test_multiline_link_titles_follow_commonmark_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "ok.md").write_text("# OK\n", encoding="utf-8")
            page = root / "README.md"
            page.write_text(
                '[ok-double](ok.md "line one\nline two")\n\n'
                "[ok-single](ok.md 'line one\nline two')\n\n"
                "[ok-paren](ok.md (line one\nline two))\n\n"
                '[ok-newline-before](ok.md\n  "line one\n  line two"\n)\n\n'
                '[broken-double](missing1.md "line one\nline two")\n\n'
                "[broken-single](missing2.md 'line one\nline two')\n\n"
                "[broken-paren](missing3.md (line one\nline two))\n\n"
                '[broken-newline-before](missing4.md\n  "line one\n  line two"\n)\n\n'
                '[broken-angled](<missing5.md> "line one\nline two")\n\n'
                '[broken-escaped-double](missing6.md "escaped \\"quote\\"\nline two")\n\n'
                "[broken-escaped-paren](missing7.md (escaped \\(paren\\)\nline two))\n\n"
                '> [broken-quoted](missing8.md\n> "line one\n> line two")\n\n'
                '[broken-code-line](missing9.md "line one\n`code`\nline two")\n\n'
                '[blank-line-breaks-double](ok.md "broken [caught](after-blank.md)\n\nclosing")\n\n'
                "[ws-blank-breaks-single](ok.md 'broken [caught2](after-ws-blank.md)\n  \t \nclosing')\n\n"
                "[unescaped-paren-breaks](ok.md (bad (paren) [caught3](after-unescaped-paren.md)\nline two))\n\n"
                '[blank-before-title](ok.md\n\n"not a title") and [caught4](after-pre-blank.md)\n',
                encoding="utf-8",
            )
            self.assertEqual(
                broken_local_links([page], root),
                [
                    "README.md: missing1.md",
                    "README.md: missing2.md",
                    "README.md: missing3.md",
                    "README.md: missing4.md",
                    "README.md: missing5.md",
                    "README.md: missing6.md",
                    "README.md: missing7.md",
                    "README.md: missing8.md",
                    "README.md: missing9.md",
                    "README.md: after-blank.md",
                    "README.md: after-ws-blank.md",
                    "README.md: after-unescaped-paren.md",
                    "README.md: after-pre-blank.md",
                ],
            )

    def test_resets_inline_code_scanning_at_commonmark_block_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "ok.md").write_text("# OK\n", encoding="utf-8")
            page = root / "README.md"
            page.write_text(
                "# heading `\n"
                "[broken](from-heading.md)\n"
                "`\n\n"
                "- item `\n"
                "- [broken](from-bullet-list.md) `\n\n"
                "1. first `\n"
                "2. [broken](from-ordered-list.md) `\n\n"
                "- outer `\n"
                "  - [broken](from-nested-list.md) `\n\n"
                "Intro `\n"
                "> [broken](from-enter-quote.md) `\n\n"
                "> Outer `\n"
                "> > [broken](from-nested-quote.md) `\n\n"
                "> # Quoted heading `\n"
                "[broken](from-after-quoted-heading.md) `\n\n"
                "Before rule `\n"
                "***\n"
                "[broken](from-thematic-break.md) `\n\n"
                "Setext heading `\n"
                "===\n"
                "[broken](from-setext.md) `\n\n"
                "Before fence `\n"
                "```\n"
                "code\n"
                "```\n"
                "[broken](from-fence.md) `\n\n"
                "Before comment `\n"
                "<!-- comment ` -->\n"
                "[broken](from-html-comment.md) `\n\n"
                "| Header ` | Other |\n"
                "| --- | --- |\n"
                "| stray ` | [broken](from-table-cell.md) ` |\n"
                "| [broken](from-table-row.md) ` | `[code](ignored-table-code.md)` |\n\n"
                "Single paragraph `[code](\n"
                "ignored-para.md)` and [ok](ok.md) and [real](after-para-code.md).\n\n"
                "Non-interrupting number `[code](\n"
                "2. ignored-num.md)` in same paragraph.\n\n"
                "Non-interrupting empty marker `[code](\n"
                "*\n"
                "ignored-empty-bullet.md)` in same paragraph.\n\n"
                "> Quoted paragraph `[code](\n"
                "> ignored-quote-code.md)`.\n\n"
                "- List paragraph `[code](\n"
                "  ignored-list-code.md)`.\n",
                encoding="utf-8",
            )
            self.assertEqual(
                broken_local_links([page], root),
                [
                    "README.md: from-heading.md",
                    "README.md: from-bullet-list.md",
                    "README.md: from-ordered-list.md",
                    "README.md: from-nested-list.md",
                    "README.md: from-enter-quote.md",
                    "README.md: from-nested-quote.md",
                    "README.md: from-after-quoted-heading.md",
                    "README.md: from-thematic-break.md",
                    "README.md: from-setext.md",
                    "README.md: from-fence.md",
                    "README.md: from-html-comment.md",
                    "README.md: from-table-cell.md",
                    "README.md: from-table-row.md",
                    "README.md: after-para-code.md",
                ],
            )


if __name__ == "__main__":
    unittest.main()
