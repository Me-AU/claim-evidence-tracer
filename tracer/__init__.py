"""Build small, auditable traces for a constrained departure-log question."""
import re
from collections import defaultdict
from hashlib import sha256

QUERY = "Kestrel 17"
DEPARTURE = re.compile(r"^The Kestrel 17 left Harbor East (\d+) minutes late\.$")
REASON = re.compile(r"^Reason for delay: ([^.!?\n]+)\.$")


def index(records):
    """Postings contain record IDs, one entry per distinct token and record."""
    by_id, terms = {}, defaultdict(set)
    for r in records:
        key = r["id"]
        if not re.fullmatch(r"[A-Z]\d{2}", key) or key in by_id:
            raise ValueError("Expected distinct record IDs like D17")
        by_id[key] = r
        for token in re.findall(r"\w+", r["text"].casefold()):
            terms[token].add(key)
    return by_id, terms


def extract(r, pattern, via):
    """Return the literal sentence, a half-open span and its record identity."""
    text = r["text"]
    for m in re.finditer(r"[^.?!\n]+[.?!]", text):
        quote = m[0].strip()
        match = pattern.fullmatch(quote)
        if match:
            start = m.end() - len(quote)
            yield {
                "value": match[1].strip(),
                "source": r["id"], "via": via,
                "span": [start, m.end()], "quote": quote,
                "sha256": sha256(text.encode("utf8")).hexdigest(),
            }


def trace(records, active, *, previous=None):
    """Look up the event, then read only its explicitly linked reports.

    A withdrawal is a transition from a supported reason to no reason with
    the departure still in scope. It never carries the prior reason forward.
    """
    by_id, terms = index(records)
    scope = set(active)
    if not scope <= by_id.keys():
        raise ValueError("Scope contains an unknown record")
    hits = sorted(scope.intersection(*(terms[t] for t in QUERY.casefold().split())))
    matches = [c for key in hits for c in extract(by_id[key], DEPARTURE, None)]
    if len(matches) > 1:
        raise ValueError("Expected at most one matching departure statement")
    departure = matches[0] if matches else None
    links = []
    reasons = []
    if departure:
        root = departure["source"]
        links = list(dict.fromkeys(by_id[root].get("reports", [])))
        for key in links:
            if key in scope:
                reasons.extend(extract(by_id[key], REASON, root))
    values = {c["value"].casefold() for c in reasons}
    if not departure:
        state, question = "unavailable", "Was this departure delayed?"
    elif len(values) > 1:
        state, question = "conflict", "Which account explains the delay?"
    elif values:
        state, question = "supported", None
    else:
        state = "withdrawn" if previous == "supported" else "unknown"
        question = "Why was the departure delayed?"
    return {
        "query": QUERY, "active": sorted(scope), "hits": hits,
        "linked_reports": links, "state": state, "open": question,
        "delay_minutes": int(departure["value"]) if departure else None,
        "cause": reasons[0]["value"] if state == "supported" else None,
        "departure": departure, "reports": reasons,
    }


def verify(records, active, candidate, *, previous=None):
    """Rebuild from trusted inputs, including the allowed scope and transition."""
    expected = trace(records, active, previous=previous)
    if candidate != expected:
        raise ValueError("Trace is stale, misattributed or outside the supplied scope")
    return True
