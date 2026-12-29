---
name: build-medical-report
description: Build or revise a private, standalone HTML medical evidence report comparing original reports, solo agent reads and optional longitudinal reads. Use for reader-facing case reports, annotated scan comparisons and runtime or token-cost summaries from existing evidence.
metadata:
  version: "1.1.0"
---

# Build a medical evidence report

Start from reviewed evidence. In TB3, follow the owning group and check its saved
inventory. Use Explain Medical Evidence for unsettled interpretations. Preserve
the exact answers, prompts, source texts and outcomes. Keep sensitive inputs,
rendered pages and captures private. Building a report grants no launch or
publication permission.

## Choose the starting point

- **Existing report** · Keep its stable links, local builder and specialist
  viewers. Reuse the [cost panel](scripts/costs.py) with its [styles](assets/costs.css)
  or adapt the scaffold without losing coordinates, measurements or controls.
- **New report** · Copy the [synthetic input](assets/example.json) into the private
  case directory. Follow the [input guide](references/input.md). One exam uses the
  same structure. Add a series column only for an actual series read.

From this skill directory, these commands create a disposable sample with Python
3.12 and the standard library. The builder requires a fresh output path.

```sh
work=$(mktemp -d)
python3.12 scripts/build.py assets/example.json "$work/example.html"
```

## Edit for the reader

1. Lead with what changed, what the original reports emphasize, and a material
   limitation. Name the reader inputs and blinding. Show time, token counts
   and API-equivalent cost with an expandable breakdown. Preserve unknowns.
2. Align the original, solo, series and assessment by finding. Keep claim-level
   cues bold and sparse. Disclose how many findings or views a curated
   summary covers and link the rest. **Crimson** marks a specific missing
   match or unexpected omission. Leave baselines, limited coverage and
   optional variants neutral. Preserve explicit negatives, including the
   difference between “no acute” and “no focal”. Treat comparable solo and
   series statements alike. Flag the overall gap in the assessment. **Green** marks a tracked relationship.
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

## Check delivery

Reconcile each read with its source and token counters. Verify totals before
rounding, source links, image identity and marker geometry. Open the actual
offline page, test filters, keyboard controls, deep links, comparison and
marks at desktop and 390 px widths. Check heading order, backdrop dismissal,
mark sync, neighbor labels and the static fallback. Check the
final path after replacement. State coverage, missing evidence and any
estimate assumptions. Keep reusable feedback in the [ledger](references/feedback-ledger.md).
