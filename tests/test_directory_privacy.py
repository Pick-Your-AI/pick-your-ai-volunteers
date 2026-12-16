import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from validate import names_a_lead  # noqa: E402


class LeadNameGuardTest(unittest.TestCase):
    def test_flags_lead_designations(self):
        for text in [
            "Lead maintainers for X. Initial lead: someone.",
            "Lead: oxferd (oxfern).",
            "Leads: alice and bob.",
            "Marketing lead: someone.",
            "Co-lead \u2013 someone",
            "Interim lead - someone",
            "Led by someone until March.",
            "Owner: someone",
            "Point of contact: someone",
            "Ask @someone for access.",
            "Lead is someone.",
            "Leads are alice and bob.",
            "Owner - someone",
            "Lead maintainer: someone",
            "Lead developer: someone",
            "Leader: someone",
            "Maintainers: alice and bob",
            "Maintainer(s): someone",
            "Maintained by someone.",
            "Owned by someone.",
            "Lead by someone.",
        ]:
            with self.subTest(text=text):
                self.assertTrue(names_a_lead(text))

    def test_allows_descriptions_without_names(self):
        for text in [
            "Lead maintainers for catalog-pipeline. Repository administration is scoped to pick-your-ai-catalog-pipeline.",
            "Lead Maintainers - AI Builder",
            "Leadership interest and onboarding for the research area.",
            "Cross-platform asset discovery using BOINC, Folding@home and osquery.",
            "Contact the operators through the issue forms.",
            "Maintainers for the research repositories.",
            "Leaders and maintainers coordinate reviews through issue forms.",
            "",
        ]:
            with self.subTest(text=text):
                self.assertFalse(names_a_lead(text))


if __name__ == "__main__":
    unittest.main()
