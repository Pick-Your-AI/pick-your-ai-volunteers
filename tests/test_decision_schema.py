import json
import sys
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import program  # noqa: E402

SCHEMA = Draft202012Validator(json.loads((ROOT / "schemas/decision.v2.schema.json").read_text(encoding="utf-8")))
METADATA = {"id": "synthetic-1", "actor": "operator-synthetic", "actor_id": 101,
            "at": "2026-11-19T12:00:00+00:00", "source": "synthetic-test-only"}


def code_accepts(command):
    try:
        program._validate_event({**METADATA, **command})
    except ValueError:
        return False
    return True


class DecisionSchemaParityTest(unittest.TestCase):
    """The published decision v2 schema must not accept commands that program.py rejects."""

    def assert_both(self, command, accepted):
        with self.subTest(command=command):
            self.assertEqual(SCHEMA.is_valid(command), accepted, "schema")
            self.assertEqual(code_accepts(command), accepted, "program.py")

    def test_receipts(self):
        for receipt in [
            "https://github.com/synthetic/repo/issues/1#issuecomment-1",
            "http://example.invalid",
            "https://example.invalid:8443/a@b?x=1",
        ]:
            self.assert_both({"action": "record_invitation_sent", "reason": "Sent", "receipt": receipt}, True)
        for receipt in [
            "https://user:secret@example.invalid/r",
            "https://user@example.invalid/r",
            "https://example.invalid/a b",
            "https://example.invalid/a\tb",
            "https://",
            "https://?x=1",
            "https:///path",
            "ftp://example.invalid/r",
        ]:
            self.assert_both({"action": "record_invitation_sent", "reason": "Sent", "receipt": receipt}, False)

    def test_blank_strings(self):
        self.assert_both({"action": "accept", "reason": "   "}, False)
        self.assert_both({"action": "refer", "reason": "Fit", "destination": " "}, False)
        self.assert_both({"action": "agree_referral", "reason": "Fit", "proposal_id": "\t"}, False)
        self.assert_both({"action": "agree_referral", "reason": "Fit", "proposal_id": "p-1"}, True)


if __name__ == "__main__":
    unittest.main()
