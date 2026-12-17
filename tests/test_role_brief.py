"""The CES 2027 brief lists effort, place, handoff and stop for every role, plus checked windows (volunteers #12)."""
import sys
import unittest
from pathlib import Path
from zoneinfo import available_timezones

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate import COVERAGE_BRIEF, role_brief_problems  # noqa: E402

HAS_TZ_DATABASE = bool(available_timezones())

# Synthetic brief: two roles and a window section with two proposed windows and an async option.
ROLES = """# Brief

| Role | When and where it can be done | Output and handoff | Stop condition |
|---|---|---|---|
| Example researcher | 30\u201345 min; remote or asynchronous | Give the receiver a checked source. | No booking. |
| Example proofreader | 30 min; remote, before printing | Give the receiver a marked proof. | No order. |
"""

WINDOWS = """
## Pick a window privately

Two **proposed remote handoff windows**, not staffed slots, for Thursday 7 January 2027:

- `16:00\u201316:30 UTC` = `08:00\u201308:30 America/Los_Angeles`: hand off a route sheet.
- `21:00\u201321:30 UTC` = `13:00\u201313:30 America/Los_Angeles`: hand off a demo result.
- **Asynchronous:** pick one row and return its artifact, or mark it not checked.

## What coverage can be shared
"""


def brief(roles=ROLES, windows=WINDOWS):
    return roles + windows


class RoleBriefTest(unittest.TestCase):
    def test_published_brief_passes(self):
        text = (ROOT / COVERAGE_BRIEF).read_text(encoding="utf-8")
        self.assertEqual(role_brief_problems(text), [])

    def test_synthetic_brief_passes(self):
        self.assertEqual(role_brief_problems(brief()), [])

    def test_missing_effort_is_reported(self):
        roles = ROLES.replace("30 min; remote, before printing", "remote, before printing")
        self.assertEqual(role_brief_problems(brief(roles)),
                         ['role "Example proofreader" needs an effort estimate in minutes, such as 30-45 min'])

    def test_a_shift_sized_role_is_reported(self):
        for effort, longest in [("150 min", 150), ("60\u2013180 min", 180), ("90-240 min", 240)]:
            with self.subTest(effort=effort):
                roles = ROLES.replace("30\u201345 min", effort)
                self.assertEqual(role_brief_problems(brief(roles)),
                                 [f'role "Example researcher" estimates {longest} min; split it so one task fits in 120 min'])

    def test_two_hours_is_still_one_task(self):
        self.assertEqual(role_brief_problems(brief(ROLES.replace("30\u201345 min", "90\u2013120 min"))), [])

    def test_missing_place_is_reported(self):
        roles = ROLES.replace("30 min; remote, before printing", "30 min; before printing")
        self.assertEqual(role_brief_problems(brief(roles)),
                         ['role "Example proofreader" must say where it can be done: remote, asynchronous, on-site or offline'])

    def test_each_place_word_counts(self):
        for place in ["remote", "asynchronous", "async", "one on-site session", "offline"]:
            with self.subTest(place=place):
                roles = ROLES.replace("30 min; remote, before printing", f"30 min; {place}")
                self.assertEqual(role_brief_problems(brief(roles)), [])

    def test_empty_output_or_stop_is_reported(self):
        roles = ROLES.replace("Give the receiver a marked proof.", "").replace("No booking.", "")
        self.assertEqual(role_brief_problems(brief(roles)), [
            'role "Example researcher" needs a stop condition',
            'role "Example proofreader" needs an output and handoff',
        ])

    def test_missing_cell_is_reported(self):
        roles = ROLES.replace(" Give the receiver a marked proof. | No order. |", " Give the receiver a marked proof. |")
        self.assertEqual(role_brief_problems(brief(roles)), [
            'role "Example proofreader" needs a cell for each of: Role, When and where it can be done, '
            'Output and handoff, Stop condition',
        ])

    def test_changed_columns_are_reported(self):
        roles = ROLES.replace("| Stop condition |", "| Notes |")
        self.assertEqual(role_brief_problems(brief(roles)),
                         ['role table columns must be Role | When and where it can be done | Output and handoff | Stop condition'])

    def test_missing_table_or_section_is_reported(self):
        self.assertEqual(role_brief_problems("# Brief\n\nNo roles yet.\n"), ["brief has no role table"])
        self.assertEqual(role_brief_problems(ROLES), ['missing section "## Pick a window privately"'])

    def test_windows_must_be_proposed(self):
        windows = WINDOWS.replace("**proposed remote handoff windows**, not staffed slots", "staffed remote slots")
        self.assertEqual(role_brief_problems(brief(windows=windows)),
                         ["window section must say the windows are proposed, not staffed"])

    def test_async_option_is_required(self):
        windows = WINDOWS.replace("- **Asynchronous:** pick one row and return its artifact, or mark it not checked.\n", "")
        self.assertEqual(role_brief_problems(brief(windows=windows)), ["window section needs an asynchronous option"])

    def test_a_utc_window_needs_its_local_time(self):
        windows = WINDOWS.replace(" = `13:00\u201313:30 America/Los_Angeles`", "")
        self.assertEqual(role_brief_problems(brief(windows=windows)), [
            'UTC window "21:00\u201321:30 UTC" needs its local time, as `HH:MM-HH:MM UTC` = `HH:MM-HH:MM Area/City`',
        ])
        no_windows = "\n## Pick a window privately\n\nProposed windows to follow.\n\n- **Asynchronous:** any time.\n"
        self.assertEqual(role_brief_problems(brief(windows=no_windows)), [
            "window section needs at least one UTC window with its local time, "
            "as `HH:MM-HH:MM UTC` = `HH:MM-HH:MM Area/City`",
        ])

    def test_window_date_is_required_and_real(self):
        windows = WINDOWS.replace(", for Thursday 7 January 2027", "")
        self.assertEqual(role_brief_problems(brief(windows=windows)),
                         ["window section needs the date the windows are on, such as Thursday 7 January 2027"])
        windows = WINDOWS.replace("Thursday 7 January 2027", "Friday 7 January 2027")
        self.assertEqual(role_brief_problems(brief(windows=windows)), ["2027-01-07 is a Thursday, not a Friday"])
        windows = WINDOWS.replace("Thursday 7 January 2027", "31 February 2027")
        self.assertEqual(role_brief_problems(brief(windows=windows)), ['window date "31 February 2027" is not a real date'])

    @unittest.skipUnless(HAS_TZ_DATABASE, "no time zone database on this machine")
    def test_wrong_local_time_is_reported(self):
        # Los Angeles is UTC-8 in January; UTC-7 would be the summer offset.
        windows = WINDOWS.replace("`08:00\u201308:30 America/Los_Angeles`", "`09:00\u201309:30 America/Los_Angeles`")
        self.assertEqual(role_brief_problems(brief(windows=windows)), [
            "window 16:00\u201316:30 UTC says 09:00 America/Los_Angeles for 16:00 UTC; on 2027-01-07 it is 08:00",
            "window 16:00\u201316:30 UTC says 09:30 America/Los_Angeles for 16:30 UTC; on 2027-01-07 it is 08:30",
        ])

    @unittest.skipUnless(HAS_TZ_DATABASE, "no time zone database on this machine")
    def test_the_date_sets_the_offset(self):
        # The same UTC window is an hour later in Los Angeles in July (daylight time).
        windows = WINDOWS.replace("Thursday 7 January 2027", "Wednesday 7 July 2027")
        windows = windows.replace("`08:00\u201308:30", "`09:00\u201309:30").replace("`13:00\u201313:30", "`14:00\u201314:30")
        self.assertEqual(role_brief_problems(brief(windows=windows)), [])

    @unittest.skipUnless(HAS_TZ_DATABASE, "no time zone database on this machine")
    def test_unknown_zone_is_reported(self):
        windows = WINDOWS.replace("`13:00\u201313:30 America/Los_Angeles`", "`13:00\u201313:30 America/Los_Angels`")
        self.assertEqual(role_brief_problems(brief(windows=windows)),
                         ['window 21:00\u201321:30 UTC names unknown time zone "America/Los_Angels"'])


    def test_every_effort_in_a_cell_is_checked(self):
        roles = ROLES.replace("30\u201345 min; remote", "15 min briefing, up to 180 min in total; remote")
        self.assertEqual(role_brief_problems(brief(roles)),
                         ['role "Example researcher" estimates 180 min; split it so one task fits in 120 min'])

    def test_a_window_in_another_spelling_is_reported_not_skipped(self):
        for spelling in ["8:00\u20138:30 UTC", "`8:00-8:30 UTC`", "16:00\u201416:30 UTC", "16:00 UTC"]:
            with self.subTest(spelling=spelling):
                windows = WINDOWS.replace("- **Asynchronous:**", f"- {spelling}: an extra window.\n- **Asynchronous:**")
                problems = role_brief_problems(brief(windows=windows))
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("needs its local time", problems[0])

    def test_an_em_dash_window_in_the_strict_form_is_checked(self):
        windows = WINDOWS.replace("`16:00\u201316:30 UTC` = `08:00\u201308:30", "`16:00\u201416:30 UTC` = `08:00\u201408:30")
        self.assertEqual(role_brief_problems(brief(windows=windows)), [])

    def test_impossible_times_are_reported_not_raised(self):
        for bad in ["`25:00\u201325:30 UTC`", "`16:60\u201316:30 UTC`"]:
            with self.subTest(bad=bad):
                windows = WINDOWS.replace("`16:00\u201316:30 UTC`", bad)
                problems = role_brief_problems(brief(windows=windows))
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("has a time that does not exist", problems[0])

    @unittest.skipUnless(HAS_TZ_DATABASE, "no time zone database on this machine")
    def test_a_window_across_midnight_utc_is_checked_on_the_next_day(self):
        windows = WINDOWS.replace("`21:00\u201321:30 UTC` = `13:00\u201313:30",
                                  "`23:30\u201300:30 UTC` = `15:30\u201316:30")
        self.assertEqual(role_brief_problems(brief(windows=windows)), [])

    @unittest.skipUnless(HAS_TZ_DATABASE, "no time zone database on this machine")
    def test_each_window_uses_the_date_written_before_it(self):
        second = ("\nAnd for Wednesday 7 July 2027:\n\n"
                  "- `16:00\u201316:30 UTC` = `09:00\u201309:30 America/Los_Angeles`: summer handoff.\n")
        windows = WINDOWS.replace("\n## What coverage", second + "\n## What coverage")
        self.assertEqual(role_brief_problems(brief(windows=windows)), [])
        wrong = second.replace("`09:00\u201309:30", "`08:00\u201308:30")
        windows = WINDOWS.replace("\n## What coverage", wrong + "\n## What coverage")
        self.assertEqual(len(role_brief_problems(brief(windows=windows))), 2)

    def test_every_date_has_its_weekday_checked(self):
        second = "\nAnd for Tuesday 9 January 2027:\n"
        windows = WINDOWS.replace("\n## What coverage", second + "\n## What coverage")
        self.assertEqual(role_brief_problems(brief(windows=windows)), ["2027-01-09 is a Saturday, not a Tuesday"])

    def test_an_effort_in_hours_counts_against_the_cap(self):
        for effort, longest in [("45 min, then 3 hours of follow-up", 180), ("2.5 h", 150),
                                ("1\u20133 hrs", 180), ("30 min, then 1,000 min", 1000)]:
            with self.subTest(effort=effort):
                roles = ROLES.replace("30\u201345 min", effort)
                self.assertEqual(role_brief_problems(brief(roles)),
                                 [f'role "Example researcher" estimates {longest} min; split it so one task fits in 120 min'])
        for effort in ["90 minutes", "1\u20132 hours", "45 mins"]:
            with self.subTest(effort=effort):
                self.assertEqual(role_brief_problems(brief(ROLES.replace("30\u201345 min", effort))), [])

    def test_a_compound_estimate_is_summed(self):
        for effort, total in [("2 hours 30 minutes", 150), ("2 h, 30 min", 150), ("1h45", 105),
                              ("1 hour and 15 min", 75), ("1\u20132 hours 30 min", 150),
                              ("2 hours 30\u201345 min", 165), ("1 h 30-45 minutes", 105), ("1 hour, 15\u201330 min", 90),
                              ("2 hours and 30 minutes", 150), ("2 hours 30-minute call", 150),
                              ("2 hours 30 min - 1 hour break", 150), ("2 hours 30 min-1 h", 150)]:
            with self.subTest(effort=effort):
                problems = role_brief_problems(brief(ROLES.replace("30\u201345 min", effort)))
                expected = ([] if total <= 120 else
                            [f'role "Example researcher" estimates {total} min; split it so one task fits in 120 min'])
                self.assertEqual(problems, expected)
        # Two separate estimates stay separate.
        self.assertEqual(role_brief_problems(brief(ROLES.replace("30\u201345 min", "1 hour; 30 min"))), [])
        self.assertEqual(role_brief_problems(brief(ROLES.replace("30\u201345 min", "2 hours; 30 min"))), [])

    def test_a_utc_window_without_a_colon_is_reported(self):
        for spelling in ["2100\u20132130 UTC", "9pm UTC", "9:30 p.m. UTC", "21h UTC", "2100Z", "16:00 GMT", "16:00 utc", "2100z"]:
            with self.subTest(spelling=spelling):
                windows = WINDOWS.replace("- **Asynchronous:**", f"- {spelling}: an extra window.\n- **Asynchronous:**")
                problems = role_brief_problems(brief(windows=windows))
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("needs its local time", problems[0])

    @unittest.skipUnless(HAS_TZ_DATABASE, "no time zone database on this machine")
    def test_zones_with_more_parts_are_checked(self):
        for local in ["`18:00\u201318:30 America/Argentina/Buenos_Aires`", "`16:00\u201316:30 America/Indiana/Indianapolis`",
                      "`16:00\u201316:30 America/Port-au-Prince`", "`13:00\u201313:30 Etc/GMT+8`"]:
            with self.subTest(local=local):
                windows = WINDOWS.replace("`13:00\u201313:30 America/Los_Angeles`", local)
                self.assertEqual(role_brief_problems(brief(windows=windows)), [])
        windows = WINDOWS.replace("`13:00\u201313:30 America/Los_Angeles`", "`19:00\u201319:30 America/Argentina/Buenos_Aires`")
        self.assertEqual(len(role_brief_problems(brief(windows=windows))), 2)

    @unittest.skipUnless(HAS_TZ_DATABASE, "no time zone database on this machine")
    def test_a_local_start_on_another_day_must_name_that_day(self):
        # 06:00 UTC on Thursday 7 January is 22:00 on Wednesday 6 January in Los Angeles.
        late = "`06:00\u201306:30 UTC` = `22:00\u201322:30 America/Los_Angeles`"
        windows = WINDOWS.replace("`21:00\u201321:30 UTC` = `13:00\u201313:30 America/Los_Angeles`", late)
        self.assertEqual(role_brief_problems(brief(windows=windows)), [
            "window 06:00\u201306:30 UTC starts on 2027-01-06 in America/Los_Angeles, not 2027-01-07; "
            "write the local date after it, such as (Wednesday 6 January 2027)",
        ])
        named = WINDOWS.replace("`21:00\u201321:30 UTC` = `13:00\u201313:30 America/Los_Angeles`",
                                late + " (Wednesday 6 January 2027)")
        self.assertEqual(role_brief_problems(brief(windows=named)), [])
        wrong = WINDOWS.replace("`21:00\u201321:30 UTC` = `13:00\u201313:30 America/Los_Angeles`",
                                late + " (Thursday 7 January 2027)")
        self.assertEqual(role_brief_problems(brief(windows=wrong)), [
            "window 06:00\u201306:30 UTC starts on 2027-01-06 in America/Los_Angeles, not 2027-01-07 as written",
        ])

    @unittest.skipUnless(HAS_TZ_DATABASE, "no time zone database on this machine")
    def test_a_local_date_does_not_set_the_next_windows_date(self):
        # Los Angeles moves to daylight time on Sunday 14 March 2027; the Saturday note must not pull
        # the next window back onto the winter offset, nor be weekday-checked twice.
        windows = WINDOWS.replace("Thursday 7 January 2027", "Sunday 14 March 2027")
        windows = windows.replace("`16:00\u201316:30 UTC` = `08:00\u201308:30 America/Los_Angeles`",
                                  "`06:00\u201306:30 UTC` = `22:00\u201322:30 America/Los_Angeles` (Saturday 13 March 2027)")
        windows = windows.replace("`13:00\u201313:30", "`14:00\u201314:30")
        self.assertEqual(role_brief_problems(brief(windows=windows)), [])
        self.assertEqual(role_brief_problems(brief(windows=windows.replace("(Saturday 13", "(Friday 13"))),
                         ["2027-03-13 is a Saturday, not a Friday"])

    @unittest.skipUnless(HAS_TZ_DATABASE, "no time zone database on this machine")
    def test_a_local_date_is_checked_without_a_rollover_too(self):
        window = "`16:00\u201316:30 UTC` = `08:00\u201308:30 America/Los_Angeles`"
        right = WINDOWS.replace(window, window + " (Thursday 7 January 2027)")
        self.assertEqual(role_brief_problems(brief(windows=right)), [])
        wrong = WINDOWS.replace(window, window + " (Friday 8 January 2027)")
        self.assertEqual(role_brief_problems(brief(windows=wrong)), [
            "window 16:00\u201316:30 UTC starts on 2027-01-07 in America/Los_Angeles, not 2027-01-08 as written",
        ])
        unreal = WINDOWS.replace(window, window + " (31 February 2027)")
        self.assertEqual(role_brief_problems(brief(windows=unreal)), ['window date "31 February 2027" is not a real date'])

    @unittest.skipUnless(HAS_TZ_DATABASE, "no time zone database on this machine")
    def test_the_midnight_rollover_uses_the_next_days_offset(self):
        # Berlin moves to summer time at 01:00 UTC on Sunday 28 March 2027, inside this window.
        windows = WINDOWS.replace("Thursday 7 January 2027", "Saturday 27 March 2027")
        windows = windows.replace("`16:00\u201316:30 UTC` = `08:00\u201308:30 America/Los_Angeles`",
                                  "`16:00\u201316:30 UTC` = `17:00\u201317:30 Europe/Berlin`")
        windows = windows.replace("`21:00\u201321:30 UTC` = `13:00\u201313:30 America/Los_Angeles`",
                                  "`23:30\u201301:30 UTC` = `00:30\u201303:30 Europe/Berlin` (Sunday 28 March 2027)")
        self.assertEqual(role_brief_problems(brief(windows=windows)), [])
        # Without the rollover the end would read 02:30, the winter offset.
        self.assertEqual(len(role_brief_problems(brief(windows=windows.replace("03:30 Europe", "02:30 Europe")))), 1)

if __name__ == "__main__":
    unittest.main()
