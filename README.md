# Claim Evidence Tracer

An investigator asks why an event happened. The records agree on the time and disagree on the cause. A useful answer should preserve that distinction all the way back to the source passages.

On our AI investigation platform, I worked from search planning through final answer review. I built the retrieval traces and changed the reviewer so it could keep a verified time while flagging a disputed cause. This Python viewer recreates that decision with a small, deterministic example.

**[Try the evidence viewer](https://me-au.github.io/engineering-case-studies/evidence.html)** · [System design and evaluation](https://github.com/Me-AU/engineering-case-studies/blob/main/cases/evidence-review.md#from-question-to-checked-answer)

[![Python tests](https://github.com/Me-AU/claim-evidence-tracer/actions/workflows/tests.yml/badge.svg)](https://github.com/Me-AU/claim-evidence-tracer/actions/workflows/tests.yml)

**The Kestrel 17 left 14 minutes late. Was a signal inspection responsible?**

The maintenance note says yes. The operations desk reports a crew change. Remove the first note and the answer changes. Remove both and the timing still stands, even though another train’s record contains the exact same explanation.

This offline Python example lets you inspect the sentence behind each claim, change the available evidence and export the result. All records are fictional.

![Two linked reports disagree about a delayed departure. The timing stays supported, while the reason remains open.](example/conflict.png)

*Conflict view. Select O06 to inspect the highlighted sentence in the operations note. D77 contains matching words about a different departure.*

## Try it

Use Python 3.10 or later and a recent browser. From the repository root run

```sh
python -m tracer
python -m unittest -v
```

Open `build/index.html` directly in the browser. No server, API key, network access or third-party package is required. The second generated file, `build/trace.json`, should match [the checked example](example/trace.json).

| Scenario | In-scope explanation | Result |
|---|---|---|
| 01 · Unknown | An unrelated departure mentions an inspection. | Delay confirmed. Cause open. |
| 02 · Supported | Include maintenance note M42. | A signal inspection is the only cited cause. |
| 03 · Withdrawn | Remove M42. | The explanation loses support. The delay remains. |
| 04 · Conflict | Restore M42 and include operations note O06. | Both accounts are shown. No cause is selected. |

Select any citation in the right panel to inspect the source. Uncheck D17 to remove the departure itself. Its linked reports can no longer establish that this train left late. **Export JSON** saves the active trace.

## How the trace is built

1. **Match the event.** An inverted index finds records containing both query tokens. A narrow sentence pattern identifies the departure in D17 and extracts the duration.
2. **Follow explicit links.** D17 lists M42 and O06. The tracer reads a cause only from a linked report currently in scope. D77 cannot answer the question.
3. **Check the claim.** Agreement permits a single cause. Disagreement keeps the alternatives, withholds the conclusion and records the unresolved question.
4. **Bind citations.** Each citation includes the record ID, link origin, exact quote, half-open character span and SHA-256 of the record text. The [verifier](tracer/__init__.py) reconstructs the expected trace from the supplied trusted records, scope and prior state. It rejects a quote attached to the wrong record even if the text is identical.

The viewer contains precomputed results for all 16 subsets of these four records, each with and without prior support. The **Withdrawn** preset models a transition from a previously supported explanation. The interface never asks a model to judge a claim.

### Change the underlying evidence

In [the fixture](example/records.json), replace the reason in M42 with `Reason for delay: a crew change.` Keep the record IDs and order, rebuild with `python -m tracer`, then refresh the page. The fourth scenario now yields one supported cause because the reports agree. Restore the fixture before running the original [expected-state checks](example/expected.json).

## Scope and credit

I wrote this independent implementation around a fixed question and explicit relationships. It handles a small sentence grammar. It does not establish whether a report is true or measure the accuracy of a deployed system. The digest detects text changes when compared to trusted input. It does not authenticate the author of a report.

[Project context](https://github.com/Me-AU/engineering-case-studies/blob/main/cases/evidence-review.md) · [Syed Ahsan Ullah Tanweer](https://github.com/Me-AU)
