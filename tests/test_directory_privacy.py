import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from validate import names_a_lead, stale_empty_claims  # noqa: E402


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


class StaleEmptyClaimTest(unittest.TestCase):
    def directory(self, observation, description):
        return {
            "teams": [{"id": "team-1", "membership_observation": observation}],
            "opportunities": [{"id": "op-1", "team_ids": ["team-1"], "description": description}],
        }

    def test_flags_empty_claim_on_team_with_members(self):
        for text in [
            "Specialty team is recorded as empty and awaiting staffing.",
            "The team is empty.",
            "Team has no members yet.",
        ]:
            with self.subTest(text=text):
                self.assertEqual(stale_empty_claims(self.directory("members_present", text)), ["op-1"])

    def test_allows_empty_claim_on_empty_team(self):
        text = "Specialty team is recorded as empty and awaiting staffing."
        self.assertEqual(stale_empty_claims(self.directory("empty", text)), [])

    def test_allows_wording_that_does_not_claim_empty(self):
        text = "Specialty team has members on GitHub, but no lead mandate is confirmed."
        self.assertEqual(stale_empty_claims(self.directory("members_present", text)), [])

    def test_allows_empty_non_team_subject_such_as_onboarding_queue(self):
        text = "The onboarding queue is empty; the team has members on GitHub."
        self.assertEqual(stale_empty_claims(self.directory("members_present", text)), [])

    def test_allows_empty_team_sentence_linking_populated_sibling(self):
        directory = {
            "teams": [
                {"id": "team-empty", "name": "Lead Maintainers - Docs", "membership_observation": "empty"},
                {"id": "team-pop", "name": "Maintainers - Docs", "membership_observation": "members_present"},
            ],
            "opportunities": [
                {
                    "id": "op-1",
                    "team_ids": ["team-empty", "team-pop"],
                    "description": "Lead Maintainers - Docs is recorded as empty and links Maintainers - Docs for review.",
                }
            ],
        }
        self.assertEqual(stale_empty_claims(directory), [])

    def test_flags_named_populated_sibling_called_empty(self):
        directory = {
            "teams": [
                {"id": "team-empty", "name": "Lead Maintainers - Docs", "membership_observation": "empty"},
                {"id": "team-pop", "name": "Maintainers - Docs", "membership_observation": "members_present"},
            ],
            "opportunities": [
                {
                    "id": "op-1",
                    "team_ids": ["team-empty", "team-pop"],
                    "description": "Maintainers - Docs is recorded as empty.",
                }
            ],
        }
        self.assertEqual(stale_empty_claims(directory), ["op-1"])


if __name__ == "__main__":
    unittest.main()
