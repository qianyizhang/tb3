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

## Cost and time

Use session receipts and the matching attempt. Record one unique `id`, a
display `label`, optional `group`, exact `model`, and timezone-aware ISO
`start` and `end` per run. Keep a consistent timing boundary and state it
in `cost_note`. Active time is the union of intervals. Summed time is their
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
