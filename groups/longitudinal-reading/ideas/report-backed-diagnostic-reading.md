+++
schema_version = 2
kind = "idea"
id = "report-backed-diagnostic-reading"
group_id = "longitudinal-reading"
title = "Read complete examinations against private clinical reports"
idea_state = "parked"
source = "codex://threads/01a0e024-3705-7a91-9181-d237131801fa"
next_action = "Seek independent blinded localization and confirm series identity, patient-side orientation, dates and measurement conventions before admitting any private CT-RATE cases. Keep BR-018 parked. Separate uncued studies have their own scoped authorizations and protocols."
+++

# Read complete examinations against private clinical reports

## Retained proposal

[BR-018](../../../docs/research-rounds/BR-018-report-backed-diagnosis.md) proposed
independent image reading with safe pre-exam context. Original radiologist reports
were to remain host-only evaluation references. The proposed 12-case CT cohort and
source preference were not recorded as a user selection. The experiment remains
parked, with zero admitted cases and zero model trials.

## Explanation audit — 2026-09-28

Actor: assistant, under the current [205-entry completion task](codex://threads/01a0e024-3705-7a91-9181-d237131801fa).
The brief and catalogue incorrectly described source reports as supplied help.
The retained protocol, archived instruction and packer agree that reports are
private. The [corrected brief](../presentation/briefs/tb3-report-backed-reading.md)
restores that boundary without changing historical bytes or outcomes.

[The audit](../presentation/sources/report-backed-reading-audit.json) verifies all
five archived scaffold hashes. Its three synthetic tests are mechanical fixtures;
they are not patient admissions. The original preparation root has no case pack,
and the experiment has no freeze or attempt records. The retained CT-RATE sample
receipt records unauthenticated access denial; the public dataset card still
requires access conditions. Current account authorization was not tested.

Assistant disposition: preserve this entry in the unfinished denominator. A
case-dependent visual cannot be completed from an empty scaffold. A question in
the current chat offers retaining the source blocker or explicitly changing this
entry to a protocol-only explainer. No user answer or scope change is recorded.
Continue the next actionable entry while this dependency remains open.

## Reopen when

An authorized source pair has checked image/report pairing, geometry, source
revision and use terms; a case claim ledger and solver/reference boundary are
specified; and explanation assets can be retained under the intended delivery
scope. Alternatively, record an explicit user decision for a protocol-only
explanation, visibly preserving zero cases and zero trials. Neither option
authorizes model execution, new clinical adjudication or silent source replacement.

## Symbolic explanation authorized — 2026-09-29

Actor: user, [core completion goal](codex://threads/01a0eaf9-dfdf-7290-aee7-6fdec7ab97da).
The goal permits scientifically faithful symbolic explanation after source-resolution
attempts, with a concise top warning and the official acquisition route. This
resolves the earlier protocol-only presentation scope question; it does not admit
a patient case or authorize model execution.

Actor: assistant. An approved unauthenticated request to the retained CT-RATE
candidate returned **401 GatedRepo**; the candidate was never a BR-018 case. The
[resolution receipt](../presentation/sources/report-backed-reading-resolution.json)
preserves both the earlier local transport failure and the later access response.
The new story illustrates complete-volume search, empty answer fields and
bidirectional private-report concordance roles. It explicitly retains **zero
admitted pairs and zero trials**, fallible report reference, and unexecuted
controls. Visual acceptance is separate and remains pending until recorded in
the explainer ledger. The real-case reopening conditions above still apply.

## Training report screen — 2026-12-29

Actor: user supplied the training CSV and requested exploratory case discovery.
Actor: assistant screened the [CT-RATE](https://huggingface.co/datasets/ibrahimhamamci/CT-RATE)
English reports independently of the earlier validation image access check.
The local file SHA-256 is `e885df178fab09dfe7a0f2bdba121d5a4efe0c89d13db6f341a3bb3f8105ada7`.
The upstream revision is unknown. This is a source screen, with no images
reviewed, cases admitted or model trials run.

All four report fields matched across reconstructions within each scan.
47,149 rows represent 24,128 scan IDs from 20,000 patients. Group by patient
before splitting. Of 330 scans with explicit series/image pointers, 17 had
multiple distinct pointers, two or more size mentions, prior-study language
and another scan for the patient. These filters can match unrelated facts.
Scan letters alone cannot establish order or the identity of a cited prior.

Of 113 prior-size mentions with two dimensions and another scan for that
patient, five matched a size written in another Findings field. These are
possible links only. A number-matching rule passed all five selected text
queries and all five controls with the matching excerpt withheld. Keep this
as a shortcut check. Require anatomical agreement using equal-size distractors
before interpreting any success as evidence of site matching.

Assistant recommendation: check each measurement against its named site and
source before scoring sums. In four deliberately reordered text examples,
assigning preselected measurements in mention order preserved all four totals
but matched only 2 of 12 sites. One of seven single-comparator target percentage
reports differed from prior-based arithmetic by over one percentage point.
Keep such discrepancies open for review. The private screen, draft text
exercise and checks live under `.local/ct-rate-discovery/`. Keep this material
separate from image solvers and the historical BR-018 protocol.

### Independent audit of the proposed longitudinal labels — 2026-12-29

Actor: assistant, verifying the user-supplied Agy analysis against the same
training file. In 308 matched patients the original aortic text search hit
3 reports with the second most common opening and 69 with selected other
openings. Accepting plaque or atheroma before the aorta as well as after it
changed those counts to 78 and 70. Explicit calcification wording still
differed (3 and 69). Neither result measures human false negatives or proves
that the opening caused the difference.

Of six apparent aortic changes, two used the descending measurement for the
ascending aorta, two had a range of 5 mm but endpoint differences of 0–1 mm,
and two retained differences of 5–7 mm in scan-letter order. Require verified
dates, vessel segment and measurement geometry before scoring progression.
Use text discrepancies and compatible opposite-side descriptions as paired
review controls. Keep clinical corrections unresolved pending independent
evidence. The private audit is in `.local/ct-rate-discovery/verification/`.

### Text-only benchmark pilot — 2026-12-29

Actor: user requested the text-only audit first. Actor: assistant built the
[private paired audit](../methods/report-audit/README.md) using 12 distinct
training patients, two claims per patient and source-linked citations.
The reference covers what the English text establishes. Correct clinical
findings, notification histories, pathology and scan chronology remain
unverified. Before promotion, collect independent blind reviews, resolve
citation alternatives and reserve unseen patients. This pilot changes the
input boundary for its own task only. BR-018 stays parked with reports hidden
from image solvers. No model trial was requested.

### Report-guided review of the selected training images — 2026-12-29

Actor: user supplied 31 scan IDs and authorized checking alternate series for
one non-chest file. Actor: assistant inspected samples from all 31 and retrieved
one additional chest series from the official source. Each of the 32 volumes
matched its report and [refined labels](https://huggingface.co/datasets/YYama0/CT-RATE-Refined)
by filename. One original file covered the head despite a chest report.
Check image coverage before grading. Refined labels describe report text.

The private review found four left rib injury candidates in the alternate
series, a similar right apical fold on five exams with only one explicit
mention, and bright foci near the aortic arch in two scans with different
report-derived labels. Keep the side, exact rib numbers, fold identity and
plaque interpretation provisional. Report-guided search cannot estimate
unaided detection or human omission rates. No reference correction, case
admission or model trial follows. Private source hashes, native coordinates,
measurements and views are in `.local/ct-rate-discovery/volumes/`.

## Uncued single-exam pilot — 2026-12-29

User decision — Run four blinded reads, without hints. The user explicitly
authorized selected CT views and measurements to OpenAI Codex for these reads.
Keep the source reports, identifiers, fifth exam and reference private.

Assistant observation — The [separate diagnostic pilot](../findings/ct-open-read-v1-results.md)
produced four spontaneous names and four coarse slice matches. Repeated
collarbone observations and discrepant renal interpretations merit independent
review. Require matched negatives and adjudicated locations before estimating
performance. Historical BR-018 remains parked and unchanged.

## Study dates and collarbone follow-up — 2026-12-29

User request — Check the held-out fifth study locally and establish the order.
This is a post-read source audit. The fifth study remains outside the four
[blinded attempts](../findings/ct-open-read-v1-results.md).

Assistant finding — The official CT-RATE training metadata at revision
`7d13bc33e987314ed0fbf285ae324fbcab6c99b3` provides `StudyDate` keyed by
`VolumeName`. The [maintainer confirms its use for intervals](https://huggingface.co/datasets/ibrahimhamamci/CT-RATE/discussions/66).
Across 47,149 rows, 2,638 training patients have multiple exam letters.
Alphabetical order is strictly chronological in 2,634, tied without reversal
in three and reversed at least once in one. Use dates for ordering and
collapse reconstructions before counting studies.

For this case all nine reconstruction rows support A through E in order.
The two early and three later studies show a large separation in sampled
left medial clavicle density, including E. The opposite side does not show
the same increase. The separation persists across sample perturbations
and alternate reconstructions. Scanner, pose and sampling differ between
periods. Clinical cause, onset and disease activity remain under review.
Reopen with matched intervening images, treatment history and independent
musculoskeletal review. Private dates, native points, measurements, checks
and the offline comparison are in `.local/ct-order/`. No new solver runs.

## Five-exam image and report comparison — 2026-12-29

User request — Extend the collarbone review across chest and upper abdomen
with matched images, source comparisons and plain-language explanations.

Assistant observation — A posterior right lung sample was less dense in D
than C and denser in E than D. The direction persisted for nine placements
and in the D/E alternate reconstructions. This exploratory region cannot
grade whole-lung disease. In D the agent and source describe trace right
pleural fluid, yet the agent's point samples aerated lung on both
reconstructions. A posterior offset reaches near-water density. Keep claim
agreement distinct from point accuracy. Clinical interpretation remains
open pending independent review of the layers and acquisition differences.

The [original reads](../findings/ct-open-read-v1-results.md) remain frozen.
Private comparison, native points, report texts and verification are in
`.local/ct-longitudinal/`. No E solver answer or new trial was added.

## Seven-exam uncued study — 2026-12-29

User decision — Run seven isolated single-exam reads and one comprehensive
longitudinal read at GPT-6.3 Astra high for a different training series.
The [protocol](../experiments/ct-seven-v1/protocol.md) records the approved
source and exposure boundary. This does not reopen BR-018.

Assistant observation — All seven files matched the gated source checksums
and acquisition metadata. A private image-only review recorded seven candidate
tracks before comparison. Local registration shifted by up to 8 mm when
changing the neighborhood, so nearby structures remain alternative matches.
The corrected synthetic route passed. A full Colima data disk blocked the
second medical image build. No medical inference had started at that point.
The user approved disk expansion and scoped recovery. The
[completed comparison](../findings/ct-seven-v1-results.md) found 18 of
18 sampled full points in the pooled single reads and 17 in the joint
report, with the last location given by slice range. One temporal link
has two plausible candidates. Keep it open pending independent spatial
review. No additional reads are planned.

## Five individual reads and one dated comparison — 2026-12-29

User authorization — Add an independent E session and a five-volume session
with study dates and technical metadata, without clinical cues. The user
approved sensitive model-selected views and measurements for both sessions
and accepted GPT-6.3 Astra. The original A–D reads remain unchanged.

Assistant observation — The [six-read comparison](../findings/ct-series-read-v1-results.md)
finds distinct lung and pleural trends, closer agreement on urinary anatomy,
and a recurring small lung focus. Different rib, vertebra and lung lobe
labels remain unresolved even with similar coordinates. The adrenal gap
persists. Seek independent spatial adjudication before clinical grading.
These two authorized reads are complete. No further runs follow from this entry.

## Five scans over 638 days — 2026-12-30

User authorization — Apply the seven-scan design to a separate series,
with five isolated reports and one independent dated joint report.
The user approved private OpenAI processing, bounded infrastructure
recovery and continued use of GPT-6.3 Astra high with extra credits.
The [study protocol](../experiments/ct-span-v1/protocol.md) records the
scope delegated to [the study owner](codex://threads/01a2c2ac-d8fc-70d1-8377-6bc53751fb8c).

Assistant observation — The [completed comparison](../findings/ct-span-v1-results.md)
found more exact points in the pooled reports and explicit time links in
the joint report. Some identities remain disputed. Seek independent
landmark review before treating those links as established. The six
diagnostic reads are complete.

## Catalogue reconciliation — 2026-12-30

Assistant decision during the [study handoff](codex://threads/01a2c274-eda8-7a63-ae3d-4930e45569c2).
Registering the 638-day series changed the shared CT-RATE catalogue record.
The open, series and seven-scan inventories pinned earlier catalogue versions.
The span inventory preceded registration and omitted the dataset dependency.
The original four inventories remain available at commit `b39f3424` under
`groups/longitudinal-reading/findings/evidence/`. Recollecting the same
targets changed only the dataset reference and its zero-artifact declaration.
All original attempt, result, freeze and artifact references were identical.
The [seven-scan study](../findings/ct-seven-v1-results.md) and
[638-day study](../findings/ct-span-v1-results.md) are complete. Their
unresolved image correspondences remain open for independent review.

## Did a missing coordinate mean a missed finding? — 2026-12-30

Assistant audit at the [user's request](codex://threads/01a2c274-eda8-7a63-ae3d-4930e45569c2).
The [five-scan comparison](../findings/ct-span-v1-results.md) counted 16/29
joint point matches. The other 13 observations came from five sites. In the
[joint attempt](../experiments/ct-span-v1/attempts/attempt-6cb47824f95a499a.json),
the reader selected eight of those observations for width measurements
(trace lines 410–413). All eight were within 3.8 mm of a locked center.
Report line 36 groups the three C observations by region. The final report
does not individually track those eight. Two other observations appeared
as centered candidate images (202, 571) and three had nearby automated
detections (209). Exposure alone cannot establish recognition or rejection.

The [seven-scan comparison](../findings/ct-seven-v1-results.md) counted 17/18.
The [joint reader](../experiments/ct-seven-v1/attempts/attempt-c7580f78a29f4c26.json)
inspected the remaining G site (476–480), sampled its density (697–700)
and described it by slice range (report line 51). Both instructions allowed
ranges. The samples differ in size and composition, and the pooled single
readers had more time in total. These checks concern location reporting.
They leave identity, clinical significance and original counts unchanged.

Private evidence and replay are in `.local/ct-joint-trace-audit/`. To
separate detection from reporting prospectively, lock each reader's own
candidate list and dispositions before narrative synthesis, then compare it
with an independent image review. No new trial or clinical grade.
