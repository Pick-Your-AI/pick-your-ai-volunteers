"""The CES 2027 brief may publish coverage by role and broad window only (volunteers #12)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate import COVERAGE_BRIEF, coverage_problems  # noqa: E402

# Synthetic brief: two roles, then the public coverage table.
ROLES = """# Brief

| Role | When and where it can be done | Output and handoff | Stop condition |
|---|---|---|---|
| Example researcher | 30 min; remote | A checked source | No booking. |
| Example proofreader | 30 min; remote | A marked proof | No order. |

## Pick a window privately

- `16:00-16:30 UTC`: proposed handoff window, not a staffed slot.

## What coverage can be shared

| Role | Window | State today | What moves the state |
|---|---|---|---|
"""

GOOD_ROWS = """| Example researcher | Pre-show / async | Unconfirmed | Volunteer accepts privately. |
| Example proofreader | Pre-print / remote | `needs handoff` | Receiver takes the proof back. |
"""


def brief(rows):
    return ROLES + rows + "\nAn offer is not placement.\n"


class CoverageBriefTest(unittest.TestCase):
    def test_published_brief_passes(self):
        text = (ROOT / COVERAGE_BRIEF).read_text(encoding="utf-8")
        self.assertEqual(coverage_problems(text), [])

    def test_published_brief_lists_all_five_roles(self):
        text = (ROOT / COVERAGE_BRIEF).read_text(encoding="utf-8")
        section = text.split("## What coverage can be shared", 1)[1]
        for role in ["Schedule and lodging researcher", "Exhibitor researcher", "Demo rehearsal partner",
                     "Materials proofreader", "Notes and follow-up editor"]:
            with self.subTest(role=role):
                self.assertIn(f"| {role} |", section)

    def test_synthetic_brief_passes_and_exact_times_outside_the_table_are_allowed(self):
        self.assertEqual(coverage_problems(brief(GOOD_ROWS)), [])

    def test_states_are_limited_to_the_public_three(self):
        for state in ["Unconfirmed", "covered", "**Covered**", "needs handoff"]:
            with self.subTest(state=state):
                rows = GOOD_ROWS.replace("Unconfirmed", state)
                self.assertEqual(coverage_problems(brief(rows)), [])
        problems = coverage_problems(brief(GOOD_ROWS.replace("Unconfirmed", "Staffed by two")))
        self.assertEqual(len(problems), 1)
        self.assertIn('state "Staffed by two"', problems[0])

    def test_missing_and_duplicated_roles_are_reported(self):
        only_one = GOOD_ROWS.splitlines(keepends=True)[0]
        self.assertEqual(coverage_problems(brief(only_one)),
                         ['role "Example proofreader" must appear exactly once in the coverage table'])
        twice = GOOD_ROWS + only_one
        self.assertEqual(coverage_problems(brief(twice)),
                         ['role "Example researcher" must appear exactly once in the coverage table'])

    def test_unknown_role_rows_are_reported(self):
        rows = GOOD_ROWS + "| Booth greeter | Show day / on site | Unconfirmed | n/a |\n"
        self.assertEqual(coverage_problems(brief(rows)),
                         ['coverage row "Booth greeter" is not a role in the brief'])

    def test_empty_window_is_reported(self):
        rows = GOOD_ROWS.replace("Pre-show / async", "")
        self.assertEqual(coverage_problems(brief(rows)), ['coverage row "Example researcher" has no window'])

    def test_private_details_in_the_table_are_reported(self):
        leaks = {
            "handle": ("Pre-show / async", "Pre-show / @synthetic-volunteer"),
            "email": ("Volunteer accepts privately.", "Write to someone@example.invalid"),
            "clock time": ("Pre-show / async", "Thu 16:00 Las Vegas"),
            "phone": ("Volunteer accepts privately.", "Call +1 555 010 0000"),
            "domestic phone": ("Volunteer accepts privately.", "Call 202-555-0123"),
            "dotted phone": ("Volunteer accepts privately.", "Text 555.010.0000"),
            "bracketed phone": ("Volunteer accepts privately.", "Call (202) 555-0123"),
            "12-hour time": ("Pre-show / async", "Sleep 11pm\u20137am"),
            "dotted am": ("Pre-show / async", "Lands 7 a.m. Thursday"),
            "24-hour time": ("Pre-show / async", "Arrives 1600h"),
            "24-hour range": ("Pre-show / async", "Asleep 2300-0700"),
            "UTC time": ("Pre-show / async", "On site 0900 UTC"),
        }
        for kind, (old, new) in leaks.items():
            with self.subTest(kind=kind):
                problems = coverage_problems(brief(GOOD_ROWS.replace(old, new)))
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("keep handles, contacts and exact times private", problems[0])

    def test_private_details_stay_out_of_coverage_diagnostics(self):
        cells = ["@synthetic-volunteer", "16:00", "someone@example.invalid", "202-555-0123"]
        rows = GOOD_ROWS + "| " + " | ".join(cells) + " |\n"
        report = "\n".join(coverage_problems(brief(rows)))
        self.assertIn("not a role in the brief", report)
        self.assertIn("use unconfirmed, covered or needs handoff", report)
        for column, value in enumerate(cells, 1):
            with self.subTest(column=column):
                self.assertNotIn(value, report)
                self.assertIn(f"coverage row 3, column {column}", report)

    def test_missing_roles_and_short_rows_do_not_repeat_private_details(self):
        text = brief(GOOD_ROWS + "| @synthetic-volunteer | Async |\n")
        report = "\n".join(coverage_problems(text.replace("Example researcher", "someone@example.invalid", 1)))
        self.assertIn("must appear exactly once", report)
        self.assertIn("needs role, window and state", report)
        self.assertNotIn("someone@example.invalid", report)
        self.assertNotIn("@synthetic-volunteer", report)

    def test_broad_windows_and_states_are_not_mistaken_for_private_details(self):
        for window in ["Pre-show / async", "After a session / async", "Pre-print / remote",
                       "Show week, 2027", "January 2027 / remote", "Day 1 / morning", "Q1 / async"]:
            with self.subTest(window=window):
                self.assertEqual(coverage_problems(brief(GOOD_ROWS.replace("Pre-show / async", window))), [])

    def test_missing_section_or_table_is_reported(self):
        self.assertEqual(coverage_problems(ROLES.split("## What coverage")[0]),
                         ['missing section "## What coverage can be shared"'])
        no_table = ROLES.split("| Role | Window")[0] + "Nothing to share yet.\n\n## Next\n\n| a | b |\n|---|---|\n| c | d |\n"
        self.assertEqual(coverage_problems(no_table), ["coverage section has no table"])


if __name__ == "__main__":
    unittest.main()
