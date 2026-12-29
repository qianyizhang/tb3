+++
schema_version = 2
kind = "idea"
id = "longitudinal-ct-correspondence"
group_id = "longitudinal-reading"
title = "Track lesion identity across CT visits"
idea_state = "exploring"
source = "codex://threads/01a0c4d1-741f-76e3-9023-1064e5a9a0c5"
+++

# Track lesion identity across CT visits

Can an agent discover, segment and link lesions across paired CTs without supplied masks?

## Prior findings

User requested bounded case acquisition, data/GT review and illustrations on
2026-09-22, following [Medical Image Reasoning Tasks](chatgpt-conversation://6ab15587-d73c-83ee-a5d8-d5defad31b8d).
This authorizes the sample review, not a model trial or task promotion.

Four Longitudinal-CT v3 patient pairs were acquired by ZIP member range requests;
300 small patient CSVs were screened. Three illustrate correspondence, merging,
new labels and disappearance; a fourth facial case is held for image/reference
review because defacing compromises interpretable original appearance. No model
runs or clinical adjudication were performed.

- [Review, exact cases, source terms and limitations](../examples/longitudinal-ct-review-20260922.md)
- [Proposed Task Brief](../presentation/briefs/longitudinal-ct-correspondence.md)
- [Geometry and source-file audit](../examples/longitudinal-ct-review-20260922.json)
- Local interactive reader: `.local/longitudinal-ct-review/review/index.html`.

Assistant recommendation, 2026-09-22: start with full baseline/follow-up CT and
marked baseline targets, requiring follow-up localization and a correspondence
graph allowing many-to-one links. Separate whole-volume new-lesion search. Compare
a fixed registration/matching baseline and a condition with both masks supplied,
with independent label permutation. The source's IDs and `inputsTr` metadata can
otherwise disclose the answer. This recommendation is not a user trial selection.

## Reopen when

Before freezing a trial, adjudicate selected image/reference pairs and comparable
coverage, resolve missing/unclear linking flags, establish coordinate conversion,
choose patient-disjoint development/evaluation cases, implement group-aware scoring
and verify an explicit solver file allowlist. Decide whether segmentation is an
endpoint or only follow-up localization is required. Set numerical tolerances only
after reference review. Obtain a separate explicit request to run agents.

## User-selected image-only comparison — 2026-09-22

The user explicitly selected full CT pairs with no masks or case-specific lesion
context, requiring native instance masks and evaluatable links/events; run Astra
medium and Sol xhigh. The generic invented format example is not an annotated
example. Localization, segmentation and association are independent endpoints.
Decision: `decision-af91b921939e40bd`, actor=user.

Assistant implementation: first compare both models on the same reviewed pair,
one independent attempt each, up to two hours, with references isolated and no
external dataset retrieval. This is a bounded exploratory study.

- [Astra medium protocol](../experiments/longitudinal-ct-image-only-astra-medium/protocol.md)
- [Sol xhigh protocol](../experiments/longitudinal-ct-image-only-sol-xhigh/protocol.md)
- [Shared generic instruction](../methods/longitudinal-ct-image-only/instruction.md)

A scoped instance-convention question was recorded during the first attempt:
source baseline labels 1/2/4 touch, while the generic prompt says a confluent
region is one instance. Connectivity is not clinical adjudication. Both model
experiments remain under review for fine-instance/event interpretation; frozen
inputs and scores are retained. [Boundary review](../examples/longitudinal-ct-instance-boundary-review.md).

Completed comparison: Astra medium captured the dominant abdominal region but
localized 2/6 fine GT instances; Sol xhigh submitted empty masks (0/6). Both
completed normally with valid artifacts, and independent replay reproduced every
original score exactly. Astra linked its one eligible reference edge correctly;
end-to-end recovery remains incomplete. This is one case, not a model ranking.
[Results and native illustrations](../findings/longitudinal-ct-image-only-comparison.md).

Assistant recommendation: retain image-only inputs, clarify distinguishable
touching-lesion conventions before a new frozen task, and review further pairs
with independent event types. No extra attempt was launched from this recommendation.

## User-requested trace attribution — 2026-09-22

The user requested reconstruction of both methods and attribution among model
capability, genuine task difficulty and instruction ambiguity. The
[trace audit](../findings/longitudinal-ct-trace-attribution.md) and finding
`longitudinal-ct-trace-attribution` retain exact step excerpts and source hashes.
Astra's single baseline mask covers 73.1%, 99.8% and 93.3% of the three abdominal
GT labels: under-separation contributes to its instance false negatives. The
separate focus is entirely omitted. Sol's retained breast candidates overlap no
GT; its final empty output reflects candidate interpretation and acceptance,
not failed file generation. Its scanner-coordinate pairing does not establish
anatomical registration. Neither attempt isolates complete event reasoning.

Assistant recommendation: clarify distinguishable touching lesions and the
generic uncertain-lesion inclusion policy, retain raw CT pairs as the primary
condition, and use separately reported component controls only if selected.
Instruction causality and expert reference partition remain unadjudicated.
No new model attempt, prompt revision, reference edit or score replacement was
performed by this analysis.

## User-selected instruction revision — 2026-09-22

Decision `decision-390f683cedae46ef`, actor=user: revise the generic instructions,
run Astra medium again, and conditionally run a narrower attribution test if
lesions remain missed. The [v2 protocol](../experiments/longitudinal-ct-v2-astra-medium/protocol.md)
preserves all images, references, scorer, runtime and budget; only generic
touching-instance and uncertain-lesion inclusion wording changes. A fresh attempt
receives no prior output or lesion-specific hint. The separately declared
localized test supplies candidate centers only if substantial lesion omission
persists; it is not scored as whole-volume discovery. Reference partition
adjudication remains open, and prompt causality cannot be established from one
original versus one revised attempt.

Completed selected work: revised Astra medium recovered 3/6 strict instances and
2/4 reference edges, versus 2/6 and 1/4 originally, but still zero complete event
groups. The separate focus retained 0% coverage at both visits, triggering the
declared fresh localized probe. With exact centers and no diagnosis/masks, the
agent inspected native axial and orthogonal views and judged both candidates
normal/benign (0/2 accepted). The remaining failure is not whole-volume search
alone; it includes recognition/inclusion disagreement with the positive reference.
This does not adjudicate the anatomy, clinical malignancy or image-only reference
suitability, and rejection leaves conditional contouring ability untested.
[Results, trace evidence and native illustrations](../findings/longitudinal-ct-v2-and-localized.md).

Assistant recommendation: expert review of the indicated source-positive focus
and image-only target suitability before additional model comparisons. If
confirmed, a known-positive point segmentation control could isolate boundary
construction but would explicitly supply positivity. No further trial is selected
or launched; original scores and source labels remain unchanged.

## User-selected second case — 2026-09-22

Decision `decision-7736bd9e5cb1412d`, actor=user: review source documentation and
GT statistics, select/download another suitable case, and run one fresh
Astra-medium attempt (explicit follow-up selection). The assistant's
[selection review](../examples/longitudinal-ct-case02-selection.md) retains the
300-patient metadata screen, six eligible cases, acquisition hashes and native
geometry checks. The selected new case has seven persistent and eight new
reference groups, mostly liver, with no touching distinct mask IDs. Preserve all
22 present instances. No model outcome informed this patient's selection.

The source card explicitly says annotators used clinical reports, while the
retained primary contract is CT-only. This is a deliberate information gap and
limits diagnostic interpretation. The exact revised v2 instructions/scientific
scorer are reused; no organ/count/location/event hint or clinical context reaches
the solver. Foreground overlap, equal-lesion scores, size strata and new-event
recovery are separated because one large lesion dominates total volume.
[Protocol](../experiments/longitudinal-ct-case02-astra-medium/protocol.md).

The second-case attempt completed normally in 17m02s, with valid outputs and
exact saved-score replay: 3/22 strict instance matches, 1/7 links, 2/15 exact
events (one persistent, one new). Foreground Dice 0.799/0.891 is dominated by
the large lesion; equal-instance Dice is 0.107. No <=1 mL instance was localized.
A reported follow-up vessel exclusion at (190,235,536) lies inside source GT14,
providing a concrete recognition/inclusion disagreement for one missed target.
All 22 survey panels were requested, but this does not isolate attention versus
recognition for the other omissions. Correct conditional associations do not
establish complete event reasoning. Source context and clinical adjudication
limitations remain; no labels or original scores were revised and no localized
follow-up was launched. [Full result and CT evidence](../findings/longitudinal-ct-case02-astra-medium.md).

## User-selected clinical-context hypothesis — 2026-09-22

Decision `decision-0025c01d8f434bf6`, actor=user: test whether missing diagnosis
and major patient context contributed to detection/recognition omissions. On
the latest case, prepare one fresh Astra-medium context-inference session and
one independent context-supplied lesion-task session. The
[predeclared design](../methods/longitudinal-ct-context-v1/protocol.md) preserves
the exact CTs, runtime and lesion scorer, with no prior outputs or direct target
hints. The supplied context is fixed before inference and does not incorporate
the first session's output.

Source review supports patient-specific released age, sex and interval, plus
cohort-level diagnosis, systemic therapy and imaging purpose. Individual clinical
reports, regimen and surgery timing are unavailable. Exact non-image metadata
is not assumed inferable from deidentified CT; calibrated unknowns are permitted.
Broad diagnosis deliberately changes the clinical prior, so this tests partial
clinical context rather than an information-free recognition intervention.
One rerun cannot distinguish context causality from stochastic run variation or
identify which supplied field matters. Original frozen scores remain unchanged.

Completed both selected attempts. The CT-only context probe inferred metastatic
malignancy and included melanoma among alternatives, while appropriately leaving
exact metadata/history unknown. With the verified background supplied, the new
lesion attempt recovered the same three reference instances as before: 3/22,
1/7 links and 2/15 events; no detection gains or losses. Contours changed but the
small-lesion bottleneck remained. The new report explicitly rejected GT2 at both
visits as cyst-like/vascular, while retained render commands skipped all native
axial planes containing bone GT7 and orthogonal crops excluded that region.
This distinguishes at least one recognition disagreement from a review-coverage
gap. GT14 remains absent without an explicit reassessment. Both native runs
completed normally and saved scores replayed exactly.
[Results, context assessment and native illustrations](../findings/longitudinal-ct-context-hypothesis.md).

The clinical-context text was delivered, but public reasoning does not establish
how it was used; no gain on one rerun is not a causal null effect. Assistant
recommendation: retain explicit broad context as a condition and, if selected,
separate coverage-controlled review from localized candidate judgment with
explicit context use. Individual clinical reports and malignancy adjudication
remain unavailable. No additional trial follows from this recommendation.

## User-selected comprehensive candidate inventory — 2026-09-22

Decision `decision-4d11c9538adb4521`, actor=user: explicitly curate and link all
plausible tumor candidates of every size, add a meaningful oncologic-review goal,
and run one fresh Astra-medium attempt. The assistant selected the goal of a
comprehensive longitudinal inventory for disease-burden and lesion-evolution
review. Keep the latest case and verified broad context fixed; withhold locations,
counts, anatomy distribution, event mix and previous outputs. The
[predeclared design](../methods/longitudinal-ct-curation-v1/protocol.md) changes
the goal, inclusion threshold, exhaustive-review wording and structured candidate
uncertainty together. It is an endpoint-only exploratory comparison, not a causal
test of a single phrase.

Source annotation is exhaustive for lesions deemed malignant, without a minimum
size; plausible-candidate curation deliberately includes additional uncertainty.
Retain every candidate mask and event, record a separate tumor probability, and
score all-candidate recovery/unmatched burden separately from the >=0.5 probable
subset's localization/mask agreement. The latter does not reinterpret events or
adjudicate clinical malignancy. The scientific scorer and original frozen scores
remain unchanged; an extra private wrapper checks the new sidecar contract.

The selected attempt completed normally in 21m11s with valid outputs and exact
saved-score replay. Five candidates yield 3/22 reference matches plus two
unmatched benign-favored thigh instances (`p_tumor=0.2`). The >=0.5 subset retains
3/22 with no unmatched instances. GT14 was gained and GT13 lost; no <=1 mL target
was recovered (0/11). Links remain 1/7; exact events fall from 2/15 to 1/15 because
the recovered GT14 event is unresolved. A report exclusion at follow-up native
(125,208,528) lies inside GT13 and explicitly calls it vascular. This is a
recognition disagreement relative to source GT, without clinical adjudication.

The trace contains 111 requested image observations, including all 19 second-pass
slab montages; generated views intersect every GT region, but sampled/downsampled
views and maximum-intensity slabs do not establish attention or conspicuity.
The inclusion policy is demonstrably used, while overall recovery remains
unchanged. Assistant interpretation: stronger goal/inclusion wording did not
resolve the bottleneck in this single bundled intervention. A blinded
native-resolution candidate/mimic recognition control would now be informative;
no additional run is implied. [Comparison, attribution and native GT panels](../findings/longitudinal-ct-curation-comparison.md).

## Original-contract reader explanation — 2026-09-27

Assistant explanation, not a new user research decision: the [original task story](../presentation/stories/longitudinal-ct-original.story.md) now separates native instance output, reference partition, omitted focus, local-ID detection matching, edge eligibility and complete typed event groups. The [audit](../presentation/sources/longitudinal-ct-original-audit.json) verifies all 18 shared frozen files, seven source members, full source/input pixel and affine identity, eight saved answers and both original metric files. Fresh saved-score replay matches every retained field within 1e-12. No model trial or historical authoring module was executed.

The instance/confluence review remains open: baseline reference IDs 1/2/4 touch, but voxel connectivity does not establish radiologic confluence or invalidate expert partitions. Astra's 2/6 strict detection includes foreground coverage of other dominant-region labels; B3/F3 has zero saved coverage. A 1/1 conditional edge score has only 1/4 eligible GT edges; no complete event group is eligible, so merging ability is not isolated. Original scientific evidence and scores are unchanged. Reader-selected crops remove search, and the source annotators' clinical-report access remains distinct from CT-only solver inputs.

Reopen scientific interpretation only with appropriate instance-convention/reference adjudication or a separately authorized, predeclared new condition. Explanation acceptance covers the reader artifact, not clinical task qualification.

## Revised-contract reader explanation — 2026-09-27

Assistant explanation, not a new research decision: the [revised task story](../presentation/stories/longitudinal-ct-revised.story.md) distinguishes generic inclusion and touching-instance rules, patient versus cohort context, explicit report decisions, native mask geometry and complete event denominators. Its [audit](../presentation/sources/longitudinal-ct-revised-audit.json) verifies 54 frozen files across three tasks, 28 source visit instances across two cases, full source/input CT equality and exact saved-score replay. Historical preparation modules were not executed; original freezes, source labels and scientific outcomes remain unchanged.

The first revised output recovers 3/6 instances and 2/4 links, with 0/2 complete events; instance/confluence review remains open. Both second-case conditions recover the same B4/F4/F13, with 3/22 instances, 1/7 links and 2/15 events. The dominant identity contributes 84.6%/94.9% of reference volume, while small-instance recovery remains 0/11 at or below 1 mL. The story shows actual native accepted-F13 contours and separately reveals source GT2 around report-selected exclusions. Report-reference disagreement is not clinical adjudication, and delivered broad context does not establish its use or a causal effect.

Reader crops remove search; reference and saved-output roles remain explicit. Context inference, localized recognition and comprehensive curation remain separate tasks. Reopen interpretation only for appropriate source/clinical adjudication, new inspectable evidence or a separately authorized predeclared condition. Explainer acceptance is not clinical task qualification.

## Localized-contract reader explanation — 2026-09-28

Assistant analysis, not a user research decision: the [localized reader audit](../presentation/sources/localized-ct-audit.json) verifies exact source/CT/cache identity, selected-reference geometry and saved-score replays. Four saved montages reconstruct byte-for-byte. The [existing finding](../findings/longitudinal-ct-v2-and-localized.md#localized-reader-audit--2026-09-28) now records a reproduced verifier gap: judgment fields and masks are validated separately, so synthetic negative judgments plus oracle masks still validate. The actual saved rejection/empty-output combination is consistent; frozen evidence and original scores remain unchanged.

The reader explanation separates supplied-location assistance, actual displayed views, attributed model judgments and delayed private reference. Source annotators had clinical reports; the solver did not. Reopen clinical interpretation only with appropriate adjudication or new inspectable evidence, and repair the consistency check only in a deliberately new task revision before any separately authorized trial. Explanation work implies no additional model run.

## CT-only context explanation, 2026-09-28

Assistant explanation under the user-selected explainer completion program:
[canonical context story](../presentation/stories/ct-context.story.md) and
[source audit](../presentation/sources/ct-context-audit.json) now isolate the
context-inference operation from the independent context-supplied lesion trial.
Four native views link the retained liver/groin claims to their cited locations;
patient metadata, cohort descriptions and unavailable individual history remain
separate. Seven unknowns and two inferences are not a 2/9 score. The unchanged
validator accepts unsupported author assertions because its declared contract is
structural; four saved-output diagnostics and exact original replay demonstrate
that boundary without changing rewards. Suggested surgery remains unadjudicated.
No further model attempt or clinical conclusion is selected here. Reopen only
with relevant individual records or a separately selected study condition.

## Was the finding already visible? 2026-12-28

Assistant proposal from the [paired-scan discussion](codex://threads/01a2bc13-d537-7271-82f3-38a496df4c71).
The user invited ideas with provisional references. No study was selected.

The [second CT pilot](../findings/longitudinal-ct-case02-astra-medium.md)
localized 3 of 22 visit-level instances. Give the reader the follow-up finding
to isolate a different question. Would a claim of interval appearance survive
review of the same anatomy on the prior scan?

Use the [121-day pair](../examples/longitudinal-ct-case02-selection.md).
Lock a baseline-only read before revealing the follow-up points in shuffled
order, mixing eight source-new findings with seven persistent controls. Require
native slice evidence, local landmarks, a prior search region in RAS mm and
an assessment of coverage and contrast. Separate prospectively marked,
visible only on review, no convincing correlate and technically indeterminate.
Record the strongest competing explanation and the resulting report wording.

Score persistent matches against hidden masks, track false claims of interval
appearance and report abstentions separately. Compare with registration alone.
Keep source event agreement separate from retrospective visibility. An automated
back-projection cannot prove absence. Freeze an independent provisional review
before seeing solver answers and leave disputed findings open. See the
[RECIST reader variability review](https://pmc.ncbi.nlm.nih.gov/articles/PMC11306910/).
Reopen for a pilot after defining coverage rules, testing plausible wrong-site
controls and selecting an explicit study scope. No treatment verdict is implied.

### Prior visibility audit, 2026-12-28

The user requested comprehensive analysis. The assistant chose report revision
as the proposed endpoint. [Cued audit, images and pilot design](../findings/longitudinal-ct-prior-visibility.md)
found one possible match (8), three without a convincing separate correlate in
the reviewed region (10, 11, 13) and four indeterminate (9, 12, 14, 15). No
definite revision is supported. A +16 mm j shift at 10 reuses persistent 5.
Only 2/4 source forward projections hit the corresponding persistent liver mask.
This audit cannot supply a blinded baseline read or a clinical reference.

Keep this pair for development. Reopen for scoring after independent readers
lock their findings, assess local comparability, verify mimic controls and
adjudicate each site. No change to existing scores or authorization for a trial.

### CT boundary alignment, 2026-12-29

The user requested one computational follow-up. The assistant's
[fixed deformation audit](../findings/longitudinal-ct-anatomy.md) recovered
3/4 persistent liver identities versus 2/4 for the better translation, with
median error 5.02 versus 10.05 mm. The extra hit on 3 disappeared with stronger
smoothing. Control 2 still missed. None of the eight prior judgments changed.
Keep 8 provisional pending independent capsule and internal landmark review.
The analysis used source centers only after fitting. No blind read, new model
trial or clinical adjudication was performed.

### Liver contour and vascular follow-up, 2026-12-29

The user requested a test of capsule segmentation and vascular landmarks.
The [same-case comparison](../findings/longitudinal-ct-capsule.md) retains 3/4
identities. Control 2 improves but misses, 3 stays inside and 5 worsens.
The darker area near 8 survives liver-edge exclusion, but similar surface
depths at two sites 8.31 mm apart cannot establish identity. No category
changes. The assistant recommends keeping the earlier field as the search aid.
Reopen with independently paired internal branches or expert review of the
posterior margin. No trial or source relabeling followed.
