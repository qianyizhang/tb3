# Four uncued CT reads name the same anatomical variant

[Protocol and exact prompt](../experiments/ct-open-read-v1/protocol.md) ·
[Evidence manifest](evidence/ct-open-read-v1-results.json)

## At a glance

All four isolated readers named an azygos fissure or lobe in the upper
right lung. Each supplied a slice range spanning a previously selected
example of the fold. None of the four corresponding English reports
explicitly names it. A fifth report does. Its examination stayed out of
the test. This establishes spontaneous mentions on four selected scans
of **one person**. It cannot estimate detection rates or clinician errors.

## Task, data and reference

The host had seen the reports and selected a conspicuous recurring feature
before launch. Each fresh GPT-6 Astra high session received a single
CT-RATE training volume and the same neutral request to read the examination.
No hints, comparisons, clinical history, case-specific labels or source reports
were provided. All four task digests match the private prelaunch ledger.
The readings are independent contexts with shared model weights. Previous
training exposure cannot be ruled out. The English report text is a comparator.
The host's points are illustrative samples without expert adjudication.

## Measured result

All four medical attempts completed with unchanged frozen inputs and reward
1 for file delivery. The two synthetic attempts are separate. The provider
rejected one model setting before inference. The second verified visual
transport and file delivery. Neither counts toward the four reads.

| Exam | Case | Attempt | Returned images | Explicit name | Host slice in reported span |
| --- | --- | --- | ---: | --- | --- |
| A | birch | attempt-0bd72acad00142b5 | 53 | yes | yes |
| B | cedar | attempt-fd4a3ed64eaa49fe | 68 | yes | yes |
| C | maple | attempt-885ca6542d06485d | 35 | yes | yes |
| D | willow | attempt-2627d43a42574a76 | 42 | yes | yes |

## Result and reference inspection

A and C provided slice ranges. B supplied a region whose approximate x
range excludes the host point by about 6 mm. D supplied a representative
point on the visible curved structure. The four slice matches are coarse
localizations. There is no segmentation score or validated 3D reference.

All four also drew attention to the same two dense adjacent vertebrae.
Two independently called asymmetric density in the left collarbone. A
post-read check at corresponding sites and the opposite collarbone found
a pronounced difference in those two scans. The source reports for those
two exams do not mention the collarbone. Its cause and timing are unresolved.

Two readers favored a cyst for a right renal fluid space where the source
reports describe collecting-system dilation. Attenuation checks support fluid
but cannot settle the anatomy. No reader singled out the source-described
right adrenal change. For three scans with a possible or likely tiny
gallstone in the source, one reader favored a gallstone, one marked a bright
focus at the liver–gallbladder boundary and called it hepatic, and one made
no such mention. The border focus needs adjudication before attributing a
localization or interpretation error. One reader cited a different aortic
diameter from the report. Check plane, landmarks and measurement convention before scoring.

## Trace and intermediate artifacts

The retained session tool outputs contained 198 images, including montages.
These counts describe returned images, not unique anatomical slices or evidence
of exhaustive inspection. The host verified saved answers byte for byte
against their trial artifacts. Local receipts pair report hashes with trace
line numbers, frame hashes, native locations in the reports and attempt IDs.
No supplemental solver turns were used.

## Failure attribution and alternatives

A missing mention can reflect search, visibility or prioritization. Observing
fluid and naming its source are separate judgments. Agreement between two
runs can reproduce an error. Differences in coverage, resolution and reporting
purpose limit comparison. There were no negative controls, blinded human
readers or independent diagnostic labels. No score was changed.

## Provenance and next test

Private material stays under `.local/ct-open-read-v1/`. Open
`blind-reads.html` offline for the original answers, native locations,
source comparison, static images and measurements. The corresponding
`evidence/<letter>/receipt.json` files link back to raw local attempts.
For a future study, include unseen patients and matched negatives, lock
landmarks and tolerances before reading, and ask independent readers to
adjudicate disputed sites without seeing the agent's interpretation.
That study would require separate authorization.

## Subsequent comparison — 2026-12-29

The E holdout applied to the original four sessions. A separately authorized
[follow-up](ct-series-read-v1-results.md) added E and a dated series read.
The original manifest pins a previous version of `datasets/ct-rate.json`.
Subsequent experiment registrations changed that registry. Use the
[combined manifest](evidence/ct-series-read-v1-results.json) to verify the
current records. The original answer hashes and outcome records remain intact.
