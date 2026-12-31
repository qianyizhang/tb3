---
name: build-medical-report
description: Build or revise a private, standalone HTML medical evidence report comparing original reports, solo agent reads and optional longitudinal reads. Use for reader-facing case reports, annotated scan timelines, longitudinal comparisons, and audits of existing report builders.
metadata:
  version: "1.2.0"
---

# Build a medical evidence report

Start from reviewed evidence. In TB3, follow the owning group and check its saved
inventory. Use Explain Medical Evidence for unsettled interpretations. Preserve
the exact answers, prompts, source texts and outcomes. Keep sensitive inputs,
rendered pages and captures private. Building a report grants no launch or
publication permission.

## Choose the starting point

- **Existing report** · Keep stable links, the local builder, registration
  checks, full-slice locators and independent slice controls. Apply the same
  reading flow below even when reusing a bespoke viewer. A previous case
  can supply mechanics. Recheck its presentation against this version before
  copying the layout. A shared [cost panel](scripts/costs.py) alone does
  not establish that the report follows the standard.
- **New report** · Adapt the [minimal case](assets/example.json) or the
  [longitudinal example](assets/series.json) in a private case directory.
  Follow the [input guide](references/input.md). One exam uses the same
  structure. Include a Series column only for an actual series answer.

From this skill directory, these commands create a disposable sample with Python
3.12 and the standard library. The builder requires a fresh output path.

```sh
work=$(mktemp -d)
python3.12 scripts/build.py assets/series.json "$work/example.html"
python3.12 scripts/audit.py "$work/example.html" --series --strict
```

## Edit for the reader

1. Lead with what changed, what the original reports emphasize, and a material
   limitation. Name the reader inputs and blinding. Show time, token counts
   and API-equivalent cost with an expandable breakdown **before the first
   image strip**. Separate included medical work, interrupted attempts and
   qualification. Label unknowns. Provide direct links to the original reads.
2. Start with a filterable finding table using Original, Solo, Series and
   Assessment. Under each image strip align the source and solo observations
   by date. Give the series reader a separate row. Keep the reviewer's own
   interpretation and any unblinded checks distinct. Keep claim-level
   cues bold and sparse. Disclose how many findings or views a curated
   summary covers and link the rest. **Crimson** marks a specific missing
   match or unexpected omission. Leave baselines, limited coverage and
   optional variants neutral. Preserve explicit negatives, including the
   difference between “no acute” and “no focal”. Treat comparable solo and
   series statements alike. Flag the overall gap in the assessment.
   **Green** marks a tracked relationship.
   **Amber** marks uncertainty, including the uncertain half of a mixed claim.
   Neutral agreement stays slate. A link across scans does not prove identity.
3. Keep the evidence and caveat beside the claim. For a series, use verified
   chronological order, dated columns, comparable views, laterality and units.
   Surface acquisition changes, gaps and unmatched regions. Label what to look
   for with a toggleable guide and matching legend. Use an approximate arrow
   when only the region is known. Avoid implying verified boundaries or growth.
4. Put impressions side by side. Group details by region, retain verbatim text
   separately and disclose prompts, provenance and checks. Explain unfamiliar
   terms where they matter.

## When reporting localization

Preserve the requested response format and distinguish the stricter point
check from task completion. State the unit and sample selection. Distinguish
unique sites, visible site-date pairs and inferred links. A report about a
group may not identify a particular lesion. Show competing matches alongside
the proposed one. A trace measurement, a displayed candidate, a final slice
range and a reported triple convey different evidence. Use the [location and
trace fields](references/input.md#location-and-trace-evidence) when relevant.

## Check delivery

Run [the HTML audit](scripts/audit.py) on the final page, including custom
builders. Use `--series` for a joint comparison. Inspect review items against
the rendered page and document equivalent behavior if the markup differs.
Check against the [delivery examples](references/input.md#delivery-checks).
Reconcile each read with its source and token counters. Verify totals before
rounding, source links, image identity and marker geometry. Open the actual
offline page, test filters, keyboard controls, deep links, comparison
and marks at desktop and 390 px widths. Check heading order, backdrop dismissal,
mark sync, neighbor labels and the static fallback. Recheck the delivered path.
State coverage, missing evidence and any estimate assumptions. Keep reusable feedback in the [ledger](references/feedback-ledger.md).
