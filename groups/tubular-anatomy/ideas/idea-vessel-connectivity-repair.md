+++
schema_version = 2
kind = "idea"
id = "idea-vessel-connectivity-repair"
group_id = "tubular-anatomy"
title = "Repair one communicating-artery connection from MRA evidence"
next_action = "Bounded feasibility experiment complete; no trial queued. Retain V01 as calibration and hold V02 as a reference disagreement. Any future promotion requires independent review of the added L-ACA-adjacent structure and a separately admitted natural segmentation-model error with reproducible prediction provenance."
decision_provenance = "Imported authored catalog state; no new user approval inferred."
idea_state = "parked"

[[sources]]
url = "https://arxiv.org/abs/2312.17670"
note = "User-pasted brainstorm citation. Earlier brainstorm session and message IDs were not supplied or retrieved. Historical topology failures motivate screening, not an agent failure claim."

[[sources]]
url = "https://pmc.ncbi.nlm.nih.gov/articles/PMC13496301/"
note = "Updated TopCoW paper; binary/multiclass distinction, annotation protocol, and hypoplastic-vessel handling."

[[sources]]
url = "https://zenodo.org/records/15692630"
note = "Public paired CTA/MRA image and mask reference source. Four MRA source candidates downloaded and technically checked."

[[sources]]
url = "https://zenodo.org/records/17358162"
note = "Matching curated centerline graph and node source. Derived from TopCoW masks, not independent anatomical truth."

[[sources]]
url = "https://zenodo.org/records/15665435"
note = "Potential author-side prediction route through released segmentation containers; not executed."

[historical_source]
path = "catalog/ideas/vessel-connectivity-repair.json"
commit = "51f3b1224d2069fe931ac28b06fd2ccf38c497ab"
sha256 = "7b514d4ed1ce0970b3aa5c58d2cceccfb6208d024a13730f6668aab896bfdc2c"
+++

# Repair one communicating-artery connection from MRA evidence

## Question

Given one small MRA region and a proposed vessel mask, an agent can use image evidence to repair a broken or false connection while preserving an annotated asymmetric or incomplete Circle of Willis configuration.

## Prior findings

Not established. The synthetic gap passes with Terra/high and an ordinary image-guided baseline. The unchanged-case Terra output fails preservation, but follows visible signal omitted from the reference near L-ACA; clinical/anatomical adjudication is unresolved. Published TopCoW errors do not transfer automatically to this binary-mask task.

## Reopen when

Bounded feasibility experiment complete; no trial queued. Retain V01 as calibration and hold V02 as a reference disagreement. Any future promotion requires independent review of the added L-ACA-adjacent structure and a separately admitted natural segmentation-model error with reproducible prediction provenance.

## Source explanation audit — 2026-09-27

Assistant observation, not a user decision or task promotion: the
[BR-025 explainer](../presentation/stories/vessel-source-screen.story.md) preserves
source curation separately from later BR-026 feasibility. The
[read-only audit](../presentation/sources/vessel-source-audit.json) verifies all
30 selected files by size, SHA-256 and retained ZIP CRC, twelve screened MRA edge
files, four image/mask grids, four present Pcom label components and expected
parent contacts. All 146 graph-node entries reproduce the stored alignment screen;
the largest nearest-foreground-centre distance is 0.33460045 mm. Shared-boundary
entries are repeated, and full VTP edge geometry is not independently validated.

[Source projections and native slices](../../../presentation/task-explorer/vessel-source/NOTICE.md)
are author teaching views with separately revealed annotations. Case 007's slice
extent is annotation-selected; it is not a solver crop. The graph source derives
from the same masks. Paired CTA labels agree, but CTA images were not reviewed.
No natural faulty prediction, admitted defect fixture, numeric verifier threshold
or model trial is added. Original receipts and outcomes are unchanged. The
reopening conditions above remain in force; commercial redistribution remains
subject to source-owner permission.

## Real-trace explainer — 2026-10-12

Assistant observation in response to the user's request for another native-data
Anatomy explainer: the [BR-026 V01 walkthrough](../findings/br026-gap-trace.md)
connects the full proposed vessel mask to MRA slices, nine logged threshold
alternatives, two local contact patches and the preserved answer. All threshold
counts and all 12 frozen verifier checks reproduce. The saved 198-voxel addition
recovers 198 of 200 authored deletions with no other edits. This adds an explanation,
not a new trial, task promotion or user research decision. V01 remains calibration;
V02's reference dispute and the reopening conditions above remain unresolved.

## Paired case 012 · Circle of Willis first

The user selected Circle of Willis reconstruction before distal pathways.
The [native CTA/MRA audit](../findings/topcow012-collaterals.md) supports
an anterior crossing and a conditional basilar route. Two posterior tracks
need junction review. The ACA strand has no demonstrated second endpoint.
This assistant assessment leaves V02 under review and the original repair
idea parked. No launch or promotion was requested.

## Case 012 · Removing endpoint guidance

The [image-only extraction follow-up](../findings/topcow012-discovery.md)
qualifies the earlier tip-based graph. The lower candidate persists more
often than the upper one. CTA loses visible basilar trunk signal below
the earlier starting point, while MRA shows a continuous trunk. Review
the source segment and the junctions separately before assigning basilar
access. This assistant finding leaves the repair decision and V02 unchanged.

## Case 012 · Source timing and contrast

The [metadata and contrast audit](../findings/topcow012-interval.md) finds
a focal CTA signal deficit without registration and matching split basilar
labels in TopBrain. Clock fields lack dates. Keep interval change and
regional contrast delay open until delayed images or dated angiographic
evidence can separate them. The original repair outcome remains unchanged.

## Case 012 · Published reference inventory

The [paired reference atlas](../findings/topcow012-atlas.md) adds the
December TopBrain grades and both centerline variant records. Reuse these
image-specific judgments separately from the clinical history question.
Three CTA points fall outside their matching masks. Review the original
locations before any scoring decision. This is an assistant source audit.
The user requested reference review before further task design.
