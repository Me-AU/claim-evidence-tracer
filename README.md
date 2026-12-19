# Claim Evidence Tracer · Checking citations when reports disagree

<a name="claim-evidence-tracer"></a>

**Two reports can disagree about the cause of a delay while the timetable remains clear.** In this fictional case, maintenance cites a signal inspection. Operations cites a crew change. An investigator needs to see both accounts and know which facts stand independently.

I built this offline Python viewer to trace each claim to its source passage and show how an answer changes when evidence disappears. It uses fixed retrieval rules and four fictional records.

The design question came from my work at GeMorph. Our AI reviewer sometimes introduced a new explanation while correcting an answer. I restricted it to evaluating claims already in the draft. This public example isolates the citation problem from the team’s AI system.

Choose **Conflict**, inspect the two passages and remove both reports. The log still shows Kestrel 17 leaving at 08:34 instead of 08:20. Export the revised answer to see which citation supports those 14 minutes.

**[Try the evidence viewer](https://me-au.github.io/engineering-case-studies/evidence.html)** · [Follow the investigation from question to answer](https://me-au.github.io/engineering-case-studies/story-investigation.html) · [System design and evaluation](https://github.com/Me-AU/engineering-case-studies/blob/main/cases/evidence-review.md#from-question-to-checked-answer)

[**Compare two retrieval rules**](evaluation/README.md) · Following the departure’s links improved exact matches from 12/16 to 16/16 subsets of the four records. On eight harder cases both rules scored 3/8. A single paraphrase hid one side of a dispute. These results concern the fictional viewer and its fixed parser.

[![Python tests](https://github.com/Me-AU/claim-evidence-tracer/actions/workflows/tests.yml/badge.svg)](https://github.com/Me-AU/claim-evidence-tracer/actions/workflows/tests.yml)

![Two linked reports disagree about a delayed departure. The timing stays supported, while the reason remains open.](example/conflict.png)

*Conflict view. Select O06 to inspect the highlighted sentence in the operations note. D77 contains matching words about a different departure.*

## Why I review claims separately

I co-designed the platform’s search planner and connected structured queries, graph traversal and text search. In a case like this, a query can establish the departure time, a graph link identifies which reports belong to the event, and a text search finds what each report says. Searching for “signal inspection” alone also turns up Kestrel **71**.

I built the platform’s citation and review logic so an investigator could retain a verified time even when the explanation failed review. In this viewer the departure log establishes the time independently. Two conflicting reports appear side by side, each attributed to its source.

In one local run, the team system passed **38 response composition tests** using simulated reviewer decisions. This separate offline viewer uses one fixed question, four fictional records and **10 tests** of its own. You can check why each answer changes without running an AI model.

The [24-case comparison](evaluation/README.md) runs this public tracer with and without the report-link filter. On eight deliberately difficult variations each method matched only three expected answers. The [row-by-row results](evaluation/results.csv) show where missing links and unfamiliar wording led to a wrong conclusion.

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
