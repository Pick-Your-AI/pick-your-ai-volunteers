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


if __name__ == "__main__":
    unittest.main()
