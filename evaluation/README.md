# When the right answer cites the wrong train

[Claim Evidence Tracer](../README.md) · [Run the experiment](run.py) · [Expected and observed outcomes](results.csv)

Two trains left late. A report for each contains exactly the same sentence about a signal inspection. If the reader cites both reports, the explanation looks convincing. Only one of those reports belongs to the train we asked about.

I tested how often that distinction changes the answer to a fixed question about Kestrel 17. I used the [public Python tracer](../tracer/__init__.py), four invented records and two ways of selecting reports. Both runs use the same parser and rules for handling agreement, disagreement and missing information.

| Inputs | Read every available report | Follow the departure’s links |
|---|---:|---:|
| Every subset of the four records | 12 of 16 exact | **16 of 16 exact** |
| Eight challenges to the wording, links or prior state | 3 of 8 exact | 3 of 8 exact |

An exact match requires the right departure ID, delay in minutes, report IDs paired with their explanations, decision state and final cause. For a dispute, both reports must be present and the final cause must stay empty. Two of the four errors in the first row would disappear if I scored only the decision state and final cause.

## The four differences

The [departure log](../example/records.json) D17 identifies a 14-minute delay. D77 belongs to Kestrel 71. In the four subsets that include both logs, the unrestricted reader uses D77 as evidence about Kestrel 17.

| Other records available alongside D17 and D77 | Read every report | Follow links from D17 |
|---|---|---|
| Neither | Inspection inferred from the other train | Cause unknown |
| Maintenance M42 | Inspection, citing M42 and D77 | Inspection, citing M42 |
| Operations O06 | A false conflict with D77 | Crew change, citing O06 |
| M42 and O06 | Dispute with an extra citation to D77 | Dispute between M42 and O06 |

The other twelve subsets include eight without D17. Both methods correctly decline to establish a delay in all eight. Counting them matters when interpreting the totals.

## Where explicit links fail

I kept the underlying event identity fixed while changing how the records express it. The expected evidence follows the intended meaning of the fictional case even when a stored link is missing or points to the wrong event.

| Challenge | Expected | Observed with links |
|---|---|---|
| Reword the departure log | 14 minutes, inspection | Lost the departure and the explanation |
| Reword the maintenance note | Inspection | Cause unknown |
| Reword the operations note in a dispute | Show both accounts | Reported only the inspection |
| Drop the link to the available maintenance note | Inspection | Cause unknown |
| Add a link to the other train | Cause unknown | Cited the other train’s inspection |
| Both reports agree | Inspection with both citations | Matched |
| Repeat the maintenance link | Cite M42 once | Matched |
| Withdraw the only relevant report after prior support | Keep the delay, withdraw the cause | Matched |

The two methods scored equally on these challenges for different reasons. Reading every report recovered the missing link but failed the withdrawal by accepting D77. Both methods missed the reworded dispute.

The most consequential miss was a small edit to O06. I changed “Reason for delay: a crew change.” to “A crew change delayed the departure.” The parser stopped recognizing a second explanation. A genuine disagreement now looked like a settled cause. **The 14-minute delay was still correct.** A reviewer checking only the timeline would have missed the error.

I would treat an unreadable linked report as a reason to flag the conclusion for review. The current tracer exposes this failure so the difference is reproducible.

## Reproduce the comparison

From the repository root, use Python 3.10 or later with the standard library.

```sh
python evaluation/run.py
```

The script reads the original fixture, makes changes in memory and checks all 48 output rows against [results.csv](results.csv). Each row has the active records, previous state, expected answer, observed answer and any error categories. One case may lose evidence and reach an unsupported conclusion at the same time. The exact-match total counts that case once. To deliberately refresh the comparison after a change, run `python evaluation/run.py --save` and review the CSV diff.

These are controlled variations of one fictional question. I selected the challenges to expose specific failure modes. Their frequencies say nothing about how common those failures are in real records. The experiment runs locally without a language model and exercises only this public implementation. The [team platform](https://github.com/Me-AU/engineering-case-studies/blob/main/cases/evidence-review.md) has a different search and review pipeline.
