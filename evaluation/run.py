"""Evaluate the public tracer against independently defined evidence labels."""

import argparse
import csv
import io
import json
import sys
from collections import Counter
from copy import deepcopy
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from tracer import trace  # noqa: E402

# Ground truth comes from the event identities and meanings in the fixture.
# In particular, a report about Kestrel 71 is never evidence for Kestrel 17.
INSPECTION = "a signal inspection"
CREW = "a crew change"
REPORTS = {"M42": INSPECTION, "O06": CREW}
IDS = ("D17", "M42", "O06", "D77")


def cases(original):
    """Yield name, inputs, available records, expected reports and prior state."""
    for size in range(len(IDS) + 1):
        for selected in combinations(IDS, size):
            labels = {k: v for k, v in REPORTS.items() if k in selected and "D17" in selected}
            yield "subsets", original, selected, labels, None

    # Each challenge changes a single aspect of the original fixture.
    one = ("D17", "M42")
    both = ("D17", "M42", "O06")
    changes = [
        ("reworded log", one, {"M42": INSPECTION}, "D17", "text",
         "Kestrel 17 departed Harbor East 14 minutes behind schedule."),
        ("reworded cause", one, {"M42": INSPECTION}, "M42", "text",
         "A signal inspection delayed the departure."),
        ("hidden conflict", both, REPORTS, "O06", "text",
         "A crew change delayed the departure."),
        ("missing link", one, {"M42": INSPECTION}, "D17", "reports", ["O06"]),
        ("incorrect link", ("D17", "D77"), {}, "D17", "reports", ["M42", "O06", "D77"]),
        ("agreement", both, {"M42": INSPECTION, "O06": INSPECTION}, "O06", "text",
         "Reason for delay: a signal inspection."),
        ("duplicate link", one, {"M42": INSPECTION}, "D17", "reports", ["M42", "M42"]),
    ]
    for name, selected, labels, record, field, value in changes:
        edited = deepcopy(original)
        edited[record][field] = value
        yield name, edited, selected, labels, None
    yield "withdrawal", original, ("D17", "D77"), {}, "supported"


def expected(active, labels, prior):
    """Only a unique explanation may appear as the conclusion."""
    if "D17" not in active:
        return None, None, [], "unavailable", None
    reports = sorted(labels.items())
    if not reports:
        state = "withdrawn" if prior == "supported" else "unknown"
        return "D17", 14, reports, state, None
    reasons = set(labels.values())
    if len(reasons) == 1:
        return "D17", 14, reports, "supported", reasons.pop()
    return "D17", 14, reports, "conflict", None


def observe(records, active, prior, method):
    source = deepcopy(records)
    if method == "all active":
        # Hold the reader, scope, departure matching and review policy constant.
        # Remove the relationship filter by passing every other record as a candidate.
        source["D17"]["reports"] = [k for k in active if k != "D17"]
    t = trace(list(source.values()), active, previous=prior)
    event = t["departure"]["source"] if t["departure"] else None
    reports = sorted((r["source"], r["value"]) for r in t["reports"])
    return event, t["delay_minutes"], reports, t["state"], t["cause"]


def errors(gold, observed):
    # These flags can overlap. Count each mismatching case only once in the total.
    event, minutes, reports, state, cause = observed
    if (event, minutes) != gold[:2]:
        yield "delay lost or incorrect"
    if set(gold[2]) - set(reports):
        yield "missed evidence"
    if set(reports) - set(gold[2]):
        yield "irrelevant evidence"
    if cause and cause != gold[4]:
        yield "unsupported conclusion"
    if state != gold[3]:
        yield "wrong state"
    if cause is None and gold[4] is not None:
        yield "missing conclusion"


def columns(answer):
    event, minutes, reports, state, cause = answer
    return [event, minutes, " | ".join(f"{k}: {v}" for k, v in reports), state, cause]


def evaluate():
    fixture = json.loads((ROOT / "example/records.json").read_text(encoding="utf-8"))
    records = {r["id"]: r for r in fixture}
    if len(fixture) != len(IDS) or set(records) != set(IDS):
        raise ValueError("Restore the four original records before evaluating.")
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    fields = ("departure", "minutes", "reports", "state", "cause")
    writer.writerow(["case", "active", "previous", "method"] +
                    [f"{side}_{f}" for side in ("expected", "observed") for f in fields] +
                    ["exact", "errors"])
    totals = {}
    for name, original, active, labels, prior in cases(records):
        gold = expected(active, labels, prior)
        group = "subsets" if name == "subsets" else "challenges"
        for method in ("all active", "linked"):
            actual = observe(original, active, prior, method)
            flags = list(errors(gold, actual))
            writer.writerow([name, " ".join(active), prior, method] +
                            columns(gold) + columns(actual) +
                            [int(gold == actual), " | ".join(flags)])
            counts = totals.setdefault((group, method), Counter())
            counts["cases"] += 1
            counts["matches"] += int(gold == actual)
            counts.update(flags)
    for (group, method), count in totals.items():
        print(f"{group:12} {method:11} {count['matches']:2}/{count['cases']} exact")
        for key in sorted(count.keys() - {"cases", "matches"}):
            print(f"  {key}: {count[key]}")
    return output.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true", help="replace the saved comparison")
    args = parser.parse_args()
    result = evaluate()
    target = HERE / "results.csv"
    if args.save:
        target.write_bytes(result.encode("utf-8"))
    elif target.read_text(encoding="utf-8") != result:
        raise SystemExit("Results changed. Inspect the inputs and tracer before updating the CSV.")
    else:
        print("All rows match the saved comparison.")
