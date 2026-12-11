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


if __name__ == "__main__":
    unittest.main()
