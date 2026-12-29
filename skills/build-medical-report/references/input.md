# Private report input

[Copy the working example](../assets/example.json). Replace every fictional
value, including the example rates. Build with the [renderer](../scripts/build.py)
using the case JSON and a new HTML path. It embeds text and images without a
server. Only the explicit price links need a connection.

## Report and evidence

- Use one or more uniquely labeled `exams` in source date order. Each includes
  `emphasis`, `original` and `solo`. Each document carries a short `impression`,
  optional `regions` mapping headings to details, and the exact `text`.
  Identify translations and omissions. For an unavailable document, say
  “Unavailable” in both fields and explain why in `limits`.
- For one exam keep only its entry in each finding, omit both levels of
  `series`, and retain only real runs. A series uses a top-level answer and
  a comparison in each finding. Put exact prompts, attempt locators
  and comparison conditions in `notes`, keyed by heading.
- A finding has a summary, a `check` with evidence locations, a visible
  `limit`, and per-exam cells keyed by the same labels. Set `status` to
  `gain`, `gap`, `warning` or `agreement` for that specific assessment.
  Supply plain text or an array of text and reviewed cue spans for original,
  solo, series and assessment. Cue values are `missing`, `tracked` and
  `uncertain`. Never infer the cue by searching for “no”. Keep contextual
  silence and explicit negatives plain. Use the same rule across readers.
- Optional `date` on every exam (YYYY-MM-DD) draws a proportional timeline.
  Put changes of scanner, coverage and other confounders in `limits`.
  Optional finding `section` groups panels in first-seen order. An exam
  cell's `metric` is a display string including units for the central plane.
- Optional `glossary` maps lowercase keys to objects with `term` and
  `definition`. Link `[visible phrase|key]` in the takeaway, emphasis,
  comparisons, checks, limits or method. Keep original texts untouched.
- A finding's exam cell can include a `view` object like this one. The
  renderer accepts a PNG or JPEG below the case directory. Missing views
  remain visible when other exams have images.

```json
{
  "file": "crops/example.png",
  "alt": "Illustrative phantom marker near the left edge",
  "source": "Synthetic phantom · axial z 12 · center (90, 60, 12) · width 80 mm",
  "marks": [
    {"kind": "arrow", "at": [22, 48], "legend": "Approximate region"},
    {"kind": "circle", "at": [69, 38], "radius": 7, "color": "cyan", "legend": "Comparison site"},
    {"kind": "landmark", "at": [50, 80], "label": "Base"}
  ],
  "slices": [
    {"offset": -1, "source": "Synthetic phantom · axial z 11", "file": "crops/prev.png"},
    {"offset": 1, "source": "Synthetic phantom · axial z 13", "file": "crops/next.png"}
  ]
}
```

Use display-oriented PNG or baseline/progressive JPEG without EXIF rotation.
`at` locates a target as x and y percentages from the top left. The arrow
stops `gap` percent of the shorter side short of it (default 6). Legacy
`arrow` plus `legend` specifies an exact tip. Circle and square `box` use
`radius` as a percent of the shorter side. Use amber or cyan, with a
legend per mark. Landmark labels appear in the enlarged view only.

Record native zero-based coordinates, source volume, axis, window, scale
and crop transform. Verify projected marks on the actual pixels. Use
integer nonzero `offset` values relative to the center. Neighbor images
require matching dimensions and consistent geometry and offset units.
The paired slider uses only shared offsets. Neighbors display their own
source without central marks or measurements. Preserve specialist viewers
for registered projections or other richer measurement behavior.

For a whole-slice toggle add `locator` inside each participating view.
Include `file`, `alt`, `source` and `box` as [left, top, width, height] in
percent of that overview. The dashed amber rectangle shows the central
crop footprint. Check the box against the original plane. The switch appears
only when both selected views have a locator. The template loads locator
and adjacent pixels on demand and resets to center when switching views.
Keep asymmetric navigation in existing viewers that support it.

## Location and trace evidence

The [series example](../assets/series.json) illustrates an optional comparison
of final-answer locations. Use one finding per selected site. Set top-level
`point_rule` to the selection, tolerance and allowed response formats.
For each eligible finding/exam cell supply `location` with a `solo` value and
a `series` value if a series answer exists. Use `point` only for a verified
matching triple. Other categories are `range`, `group`, `description`,
`unmatched` and `disputed`. Classify the location, independently of whether
the proposed longitudinal identity is plausible. Reserve `disputed` here for
a disputed point match. Leave open temporal links in the assessment.

The builder counts each explicit cell once and uses the same denominator for
both roles. Omit the field outside the selected sample, including supporting
views of a site already counted. Verify the result against the retained match
ledger. If a reader did not complete, omit the comparison or use a clearly
labeled separate table. Never convert a missing run into an unmatched point.

Optional `trace` in the same cell is separate. For each reviewed role specify
`stage` (`measured`, `inspected`, `displayed` or `automated`), an exact
`source` locator and a factual `note`. Check the trace and answer before
asserting any omission. Automated selection and image exposure cannot
establish recognition. Trace entries never change the final point count.

## Cost and time

Use session receipts and the matching attempt. Record one unique `id`, a
display `label`, optional `group`, exact `model`, and timezone-aware ISO
`start` and `end` per run. Keep a consistent timing boundary and state it
in `cost_note`. Set `run_id` on each solo or series document to its matching
run ID to display the corresponding time, model, token count and estimate.
Include only the declared scope in `runs`. Keep separate subtotals for excluded
qualification or interrupted work in the cost note or ledger. Active time is the union of intervals. Summed time is their
sum. Describe exclusions, including setup, retries or preparation as relevant.

Each `calls` entry holds **disjoint** token counts. For inclusive input,
subtract cached reads and writes to get `input`. Enter those removed counts
as `cached` and `write`. Include reasoning once in `output`. For Codex,
check the sum of individual last-call records against the final cumulative
counters and retained run result. Avoid summing cumulative snapshots. Investigate
duplicates, missing records or inconsistent totals before estimating.

Set `rates` by exact model with a checked date, HTTPS source and USD per
million for each bucket under `standard`. Omit `threshold` for flat rates.
For tiered pricing set the input `threshold`. When a request exceeds it, supply the corresponding `long` card for
the whole call. Use the matching service tier and retention policy. Never
apply the threshold to a session total. The renderer supports this two-tier
schedule. For unsupported pricing or unknown tier splits, omit that rate card,
retain observed tokens and explain the gap. Omit `calls` for unavailable usage.
For no run data omit `runs`. A partial dollar estimate states priced coverage.


## Delivery checks

Run `python3.12 scripts/audit.py CASE.html --series` from the skill directory
for a series comparison. For a revision add `--baseline PRIOR.html` to
compare IDs and unique embedded base64 image bytes, including the off-center
bank. Duplicated images count once. A deliberately changed crop can be valid
after inspection. Confirm source bindings separately because byte sets cannot
detect swapped panels. Omit `--series` otherwise. The command reports counts
and check names with up to five example line numbers per local markup issue,
without printing source text. Insert term links only while rendering authored
prose. Global replacements across serialized HTML can split image tags, alter
verbatim text or put links in accessible names. Issues return a nonzero exit
status. `--strict` also fails on review items. A custom layout may need manual
review because the parser looks for English table headings, named articles,
reading cards with nested disclosures and the standard cost markup.

- Before the first image, check the source summary, links, scope, filter
  counts, time and cost. Jump from a disputed row to its evidence and back.
- At the strip, check one early baseline, one specific gap and one disputed
  link where present. Inline colors should apply only to the relevant claim.
- Compare two nonconsecutive dates, switch the order, open the whole slice,
  return to the crop and inspect a neighbor. The displayed dates, source
  coordinates, day difference, guide meaning and captions must follow selection.
- Open a term and a full answer by keyboard. Test reload, active navigation,
  local scrolling, mark state, offline behavior and static access to evidence.

A structural check cannot establish medical correctness, honest coverage,
image binding, accessible interaction or equivalence of two measurements.
