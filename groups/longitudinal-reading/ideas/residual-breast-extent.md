+++
schema_version = 2
kind = "idea"
id = "residual-breast-extent"
group_id = "longitudinal-reading"
title = "Measure residual lesion extent"
next_action = "Assistant recommends deferring trials until fresh cases have adjudicated boundaries, resolved units and one prospective measurement definition."
source = "codex://threads/01a0bde4-e30d-71c3-8ae4-19d377aee51d"
decision_provenance = "Assistant proposal; user requested explanation, not trial selection."
historical_ids = [
    "BR-043-C05",
]
idea_state = "exploring"

[[links]]
label = "Proposal and visual explanation links"
path = "docs/research-rounds/BR-043-medical-next-tasks.md"
+++

# Measure residual lesion extent

## Question

Measure residual lesion extent

## Prior findings

BR-037 exposed unresolved measurement reliability and source diameter units. Reduced enhancement, longest diameter, functional tumor volume and pathology response are different endpoints.

## Reopen when

Assistant recommends deferring trials until fresh cases have adjudicated boundaries, resolved units and one prospective measurement definition.


## Explainer audit — 2026-09-27

Assistant source/engineering review for the [MRI task](../presentation/briefs/tb3-longitudinal-mri.md) rechecked 354 original frozen files and reproduced both P03 saved component-box methods (−5.9% versus −27.2%). [The source audit](../presentation/sources/longitudinal-mri-audit.json) retains native geometry checks, method definitions and source-reference boundaries. The [canonical story](../presentation/stories/longitudinal-mri.story.md) connects actual images to citations, phase choice, measurements, uncertainty and forecast baselines.

The diagnostic comparison does not resolve clinical measurement validity or source workbook diameter units. Source-VOI selected reader crops remove search; no new model run, adjudication or score revision occurred. All three next-visit source diameters decreased, so an always-smaller baseline ties the neutral forecasts. The existing reopening conditions remain unchanged. This is an assistant explanation, not a new user research decision.


## Native trace explanation — 2026-10-12

Assistant presentation review added a [native-context replay](../presentation/stories/br037-native-trace.story.md)
for one P03 neutral attempt, with a [source-pinned review](../presentation/native-mri-trace/canonical-review.md).
It connects the full 122-volume inventory and sixteen selected dynamic previews to
actual delivered images, independent visit grids, logged operations, saved
component-box spans and citations. A delivered projection's laterality-label
correction remains chronological; saved files do not replace the delivered pixels.

The source FTV trajectory, unresolved raw-diameter units, mechanical-only contract
and always-smaller baseline remain explicit. This is an assistant explanation under
the user's presentation-enhancement request, not a new user research decision.
No trial, score revision, clinical adjudication or measurement rerun occurred;
existing reopening conditions remain unchanged.

## Paired discovery and reconciliation pilot

The user requested trying both approaches. The [V1/V2 audit](../findings/ispy2-paired-extent-audit.md)
reproduced both P03 source maps and identified a possible pre-existing separate
focus. Ask whether including it changes extent, and predict its persistence on
the next scan. Keep source percentages exclusive to the reconciliation arm.
The analysis was retrospective. No new model attempt, clinical adjudication or
promotion decision occurred. The absolute-diameter and fresh-case limits remain.

## Distant enhancement and persistence check

The [four-visit P03 follow-up](../findings/ispy2-paired-extent-followup.md)
contradicted the original persistence prediction at both later visits.
Two large branch neighborhoods accounted for about 38% of the matched distant
increase. Keep extent, enhancement and correspondence separate in future tasks.
The retrospective measurements do not resolve tissue identity or change prior scores.

## Four-visit report — 2026-12-30

Assistant delivery under the [report request](codex://threads/01a2c274-eda8-7a63-ae3d-4930e45569c2).
The private report at `.local/ispy2-p03-report/four-visits.html` brings the
[paired audit](../findings/ispy2-paired-extent-audit.md) and
[follow-up](../findings/ispy2-paired-extent-followup.md) together. The replay
matched all four saved visit records byte for byte. Keep the original study
regions separate from a fixed physical region mapped across visits. These give
different changes beyond 25 mm (+1.570 and +1.535 cc respectively). Neither
settles tissue identity. The two earlier model sessions saw only V1 and V2.
No new MRI trial, score revision or clinical adjudication occurred.

## Remaining distant signal

The [four-visit residual audit](../findings/ispy2-residual-signal.md) separates
the remaining 0.954 cc increase into shape and kinetic patterns. Region 92
passes the original cutoff only at V2, but the lower cutoff finds nearby
signal on all visits. Keep tissue attribution open for independent review.

## Four-exam reading design

The user invoked the series-study workflow for the [MRI discussion](codex://threads/01a2bc66-93dd-7f90-b5f6-f9ff2b359781).
The [new protocol](../experiments/mr-series-v1/protocol.md) separates isolated
reports from dated linkage on the same images. The operator has seen prior
findings. The user subsequently authorized four visits for this separate condition.
[All five reports arrived](../findings/mr-series-v1-results.md). Each
condition localized all 11 selected observations. The joint reader explicitly
linked the later outer finding to earlier tissue. A replay shows how volume
outside its selected components explains the opposing early trends. The
operator's review was retrospective. The earlier task, clinical adjudication
and promotion criteria remain unchanged.
