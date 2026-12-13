import json
import unittest
from pathlib import Path

from tracer import trace, verify
from tracer.__main__ import generate

HERE = Path(__file__).parent / "example"


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.records = json.loads((HERE / "records.json").read_text())
        self.scope = ["D17", "D77", "M42"]

    def test_four_scenarios(self):
        expected = json.loads((HERE / "expected.json").read_text())
        previous = None
        for state, case in expected.items():
            with self.subTest(state=state):
                t = trace(self.records, case["active"], previous=previous)
                self.assertEqual(t["state"], state)
                self.assertEqual(t["delay_minutes"], case["delay"])
                self.assertEqual(t["open"], case["open"])
                self.assertEqual([r["value"] for r in t["reports"]], case["causes"])
                self.assertEqual([c["source"] for c in [t["departure"], *t["reports"]]], case["evidence"])
                self.assertEqual(t["cause"], case["causes"][0] if state == "supported" else None)
                previous = state

    def test_same_quote_on_wrong_record(self):
        t = trace(self.records, self.scope)
        wrong = self.records[-1]
        forged = next(extract_report(wrong))
        self.assertEqual(forged["quote"], t["reports"][0]["quote"])
        t["reports"][0] = forged
        with self.assertRaises(ValueError):
            verify(self.records, self.scope, t)

    def test_no_departure(self):
        t = trace(self.records, ["M42", "O06", "D77"])
        self.assertEqual(t["state"], "unavailable")
        self.assertFalse(t["reports"])
        self.assertIsNone(t["delay_minutes"])

    def test_unrelated_note_cannot_support(self):
        self.assertEqual(trace(self.records, ["D17", "D77"])["state"], "unknown")

    def test_unlinked_report_cannot_support(self):
        self.records[0]["reports"] = []
        self.assertIsNone(trace(self.records, self.scope)["cause"])

    def test_changed_text_invalidates_old_citation(self):
        old = trace(self.records, self.scope)
        self.records[1]["text"] = "Reason for delay: fog."
        with self.assertRaises(ValueError):
            verify(self.records, self.scope, old)
        self.assertEqual(trace(self.records, self.scope)["cause"], "fog")

    def test_removed_then_restored(self):
        before = trace(self.records, self.scope)
        without = trace(self.records, ["D17"], previous="supported")
        self.assertIsNone(without["cause"])
        self.assertEqual(before, trace(self.records, self.scope, previous=without["state"]))

    def test_scope_cannot_be_expanded_by_a_trace(self):
        with self.assertRaises(ValueError):
            verify(self.records, ["D17"], trace(self.records, self.scope))

    def test_duplicate_id(self):
        with self.assertRaises(ValueError):
            trace(self.records + [self.records[0]], self.scope)

    def test_all_viewer_combinations(self):
        table = generate(self.records)["traces"]
        self.assertEqual(len(table), 32)
        for t in table.values():
            for c in [t["departure"], *t["reports"]]:
                if c is None:
                    continue
                self.assertIn(c["source"], t["active"])
                text = next(r["text"] for r in self.records if r["id"] == c["source"])
                self.assertEqual(text[slice(*c["span"])], c["quote"])


def extract_report(record):
    from tracer import extract, REASON
    return extract(record, REASON, "D17")


if __name__ == "__main__":
    unittest.main()
