# Could the eight new liver findings be seen on the prior CT?

**None of the eight warrants a definite change to “previously visible” on this review.**
One deserves a targeted second read, three have no convincing separate correlate in
the reviewed region, and four remain indeterminate. All eight lack an independent
visibility judgment. Prospective recognition is unknown for every site.

Longitudinal-CT v3 · `bcbe3365e6` · 121 days · assistant review, 2026-12-28.
This is a cued research review of a selected pair. No original report was supplied
for amendment. The wording below describes what the images support in this exercise.

![Finding 8 has a possible prior focus near a rib. For finding 10 the conspicuous neighbor already belongs to persistent label 5.](../../../.local/longitudinal-ct-prior-visibility/two-sites.png)

**Read the two rows differently.** On top, test whether the darker area stays
inside the liver as the rib and surface move through the stack. Below, follow the
green focus forward before assigning a second identity. The yellow ticks locate
an automatic estimate. Only the cyan and green outlines are source masks. These
selected slices use light smoothing. The linked stacks below preserve native pixels.

## What would change the comparison?

**8 — Possible prior correlate.** At baseline (195,347,416), the center is darker
than its surroundings on five consecutive axial images, k 414–418. The ring minus
center differences are 16, 6, 14, 7 and 21 HU. The follow-up focus also sits near
a rib. In the [three planes](../../../.local/longitudinal-ct-prior-visibility/planes-1.png)
there is a focal depression in attenuation, but the prior margin is difficult to
separate from the body wall. Moving the sampling center 16 mm posteriorly produces
an even larger 3D difference (16 versus 11 HU). A dark spot alone is weak evidence.

Two local fits agree within 2 mm of each other but place the center 7.1 and
8.5 mm from the source estimate. At those locations the 3D difference drops to 8
and 3 HU. A fit can follow the rib instead of the moving liver. Ask a second
reader to trace the capsule, identify an internal branch or comparable landmark
and check for continuity with extrahepatic tissue on unsmoothed slices. A discrete
intrahepatic focus at the intended site would support revision. Continuity with
the edge or a different anatomical site would argue against it.

> Suggested wording for 8 — A subtle low-attenuation area may be present at the
> corresponding site on the prior CT. Its relationship to the liver margin limits
> confidence in a match.

**10 — A real finding at the wrong site.** The baseline estimate is
(191,267,400). The nearby focus at (191,283,401) is already paired with
follow-up label 5. Its center lies 15.7 mm from the projected site for 10.
Shifting the projection by +16 mm along j lands inside label 5 and yields
17 HU of local contrast versus 0 HU at the projection. Follow-up k 520–523
shows the two distinct identities. Accepting the darkest neighbor would
double-count 5. A separate baseline focus anterior to 5 would change this read.

> Suggested wording for 10 — The posterior focus was present previously.
> I cannot identify a separate prior correlate for the more anterior focus.

## Review ledger

Each ID opens an axial stack with 21 baseline slices centered on the estimate
and seven follow-up slices centered on the annotation. Coordinates are zero-based
native (i,j,k). **Δ HU** is the median in a 6–9 mm spherical shell minus the
median in a 3 mm core. Positive values mean a darker center. **Spread** is the
distance between two fitted prior locations. It measures sensitivity to the
chosen neighborhood, with no diagnostic threshold. These are exploratory readings
after seeing the labels. A negative search is limited to these views.

| ID | Follow-up center · mL | Estimated prior center | Δ HU prior → follow-up | Spread, mm | Provisional judgment and strongest alternative |
| --- | --- | --- | ---: | ---: | --- |
| [8](../../../.local/longitudinal-ct-prior-visibility/liver-08.png) | 172,321,539 · 1.681 | 195,347,416 | 11 → 13 | 2.0 | **Possible.** Check the rib and capsule as above. |
| [9](../../../.local/longitudinal-ct-prior-visibility/liver-09.png) | 217,184,537 · 0.851 | 234,220,418 | 2 → 17.5 | 17.6 | **Indeterminate.** Faint mottling deep to the anterior surface. Fits pick different parenchyma. Need an internal landmark. |
| [10](../../../.local/longitudinal-ct-prior-visibility/liver-10.png) | 170,237,520 · 0.951 | 191,267,400 | 0 → 18 | 4.9 | **No convincing separate correlate.** Exclude persistent 5 before considering another focus. |
| [11](../../../.local/longitudinal-ct-prior-visibility/liver-11.png) | 232,205,523 · 1.130 | 252,242,401 | 1 → 15 | 4.9 | **No convincing correlate.** The adjacent cleft is evident at both visits. Check whether any darkness persists away from its edge. |
| [12](../../../.local/longitudinal-ct-prior-visibility/liver-12.png) | 123,217,533 · 0.331 | 138,248,410 | 0 → 15 | 17.7 | **Indeterminate.** Smallest focus. The larger nearby 13 is visible in the same follow-up field. Establish two distinct sites before matching either. |
| [13](../../../.local/longitudinal-ct-prior-visibility/liver-13.png) | 122,206,528 · 2.880 | 139,235,405 | −9 → 7.5 | 4.9 | **No convincing correlate.** Clear rounded follow-up focus inward from the rib. No comparable prior focus at the estimate or the alternative centers. Check 12 separately. |
| [14](../../../.local/longitudinal-ct-prior-visibility/liver-14.png) | 185,235,537 · 2.379 | 202,269,415 | −3 → 13 | 26.2 | **Indeterminate.** One fit reaches the search boundary near the expanding mass. Trace the possible vessel and distinguish the mass margin before judging the prior. |
| [15](../../../.local/longitudinal-ct-prior-visibility/liver-15.png) | 282,166,534 · 0.618 | 296,197,417 | −9 → 8 | 12.8 | **Indeterminate.** Thin superficial location. The curved surface and adjacent low-density tissue can dominate the shell. Confirm depth from the capsule. |

[Matched planes 8–11](../../../.local/longitudinal-ct-prior-visibility/planes-1.png)
· [12–15](../../../.local/longitudinal-ct-prior-visibility/planes-2.png)
· [Alternate centers for all eight](../../../.local/longitudinal-ct-prior-visibility/alignment.png)
· [Local measurements and RAS coordinates](../../../.local/longitudinal-ct-prior-visibility/measurements.json)

For 11 and 13, use “No convincing correlate identified in the reviewed prior
region.” For 9, 12, 14 and 15, use “Prior visibility is indeterminate” with the
specific limitation above. No site supports dating biological onset. A small or
low-contrast pre-existing lesion can be unapparent. A visible focus can also
be unrelated to the follow-up finding.

## What the controls can check

The seven persistent identities allow direct testing of **forward** projections.
The source gives **backward** projections only for the eight new labels.
A forward miss warns against point matching. It cannot set a backward error
radius. Distances are from projected points to annotated centers in physical mm.
A hit means the nearest native voxel carries the same label.

| Control | Source forward error · hit | 22 / 36 mm reverse fit error · hits | Interpretation |
| --- | --- | --- | --- |
| [2](../../../.local/longitudinal-ct-prior-visibility/liver-02.png) · liver | 16.97 · no | 12.15 / 15.17 · neither | Clear dark focus in both visits despite three missed point tests. |
| [3](../../../.local/longitudinal-ct-prior-visibility/liver-03.png) · liver | 8.76 · no | 7.94 / 9.46 · neither | The two fits agree within 2 mm yet both miss. Prior 3D Δ is 0 HU. |
| [4](../../../.local/longitudinal-ct-prior-visibility/liver-04.png) · liver | 12.54 · yes | 22.05 / 21.88 · both | A very large mask accepts imprecise centers. Both reverse fits hit the search limit. Crops truncate the mass. |
| [5](../../../.local/longitudinal-ct-prior-visibility/liver-05.png) · liver | 3.14 · yes | 2.12 / 7.84 · smaller only | Useful competing identity for 10. |
| 1, 6 · nodes | 1.45, 2.42 · both | outside liver analysis | Separate anatomical controls. |
| 7 · skeletal | 1.37 · yes | outside liver analysis | One source link only. |

[Persistent liver sites in three planes](../../../.local/longitudinal-ct-prior-visibility/planes-3.png)
· [Original case views and geometry](../examples/longitudinal-ct-case02-selection.md)

Forward hits were **2/4 liver and 3/3 elsewhere**. The reverse fits hit **2/4
and 1/4** liver masks respectively. A registration-only rule could easily turn
a persistent lesion into an apparent interval finding. Likewise, requiring
positive core contrast would discard control 3. These checks test coordinates
and possible failure modes. No sensitivity, specificity or prevalence estimate
for readers follows from one selected patient.

### How to reproduce the checks

- Both native CTs and masks have matching within-visit grids. The in-plane
  spacing is 0.9765625 mm. Slice steps are 2.0 mm at baseline and 2.5 mm at
  follow-up. Subtract 0.5 from source center fields before indexing. All 22
  present centroids agree with the masks under this convention. Applying it to
  automatic projections is an assumption. Use each image affine for RAS mm.
- All eight projected neighborhoods fit in the scan. The stacks cover about
  67 mm in-plane and ±20 mm through-plane at baseline. Array coverage alone
  does not establish matching liver tissue or equivalent enhancement. Timing,
  reconstruction and diagnostic adequacy remain unconfirmed. [Contrast timing
  can change conspicuity](https://pubmed.ncbi.nlm.nih.gov/7863882/).
- For the reverse fits, initialize every liver site with the componentwise median
  displacement of the eight source projections in spacing-scaled image axes.
  Search translations of ±20 mm per axis every 2 mm using normalized correlation
  of 10–22 or 10–36 mm shells around the follow-up center. Clip to −50…200 HU,
  smooth with a 1.25 mm Gaussian and interpolate linearly. The central exclusion
  reduces direct matching to the target, but cannot exclude a large mass. Both
  fits share initialization and data. Neither is an independent reference.
- For attenuation use unsmoothed native data. The nine-slice profiles use
  2D disks and rings of the same radii centered on the rounded pixel. The 3D
  measurements use fractional centers. Six additional samples per projection
  are displaced 16 mm along +i, +j, +k, −i, −j, −k. These deliberately simple
  stress tests can sample vessels, fat or an annotated lesion. They are **not
  verified negatives**. No threshold or control was prespecified before this audit.

## Proposed blinded pilot

**Primary question.** When given a specific follow-up finding, can a reader
choose defensible comparison wording, localize the supporting evidence and
reject a plausible alternative? Keep this exposed pair for development. Use
fresh readers with no access to this audit for a blinded assessment.

1. **Establish an independent reference first.** Two abdominal radiologists
   separately read the baseline CT alone, lock their inventories and confidence,
   then review the paired CTs with identical cues. Hide source IDs, event mix,
   projections, masks, prior outputs and this ledger. Record the follow-up
   finding's own credibility separately. A third reader reviews disagreements.
   Retain initial calls, rationale and unresolved cases. A later scan or original
   report, if legitimately available, provides a separately logged check on
   identity or documentation. Neither proves unaided visibility. Freeze this
   provisional reference before evaluating a solver.
2. **Lock the reader's baseline.** Supply the full cleaned baseline CT only, with
   native geometry, standard viewer tools and no cue count. Save immutable marks,
   confidence, alternative explanations and draft wording with a digest. Withhold
   follow-up bytes until the lock. A baseline mark must identify the same focus
   under one-to-one review. A broad region or organ name is insufficient.
3. **Reveal the pair.** Provide the full follow-up CT, interval and shuffled
   anonymous follow-up points, one per real finding. Keep the four liver controls
   in the primary mix. Report the two nodes and skeletal site separately. Log
   every revision against the locked read. For each cue record the native slice
   range, a prior RAS search region, a point if present, two anatomical anchors,
   coverage, contrast, confidence, strongest alternative and one comparison sentence.
4. **Challenge the decision.** After the free matches are locked, present
   reader-verified competing prior sites in random order alongside credible
   matches with a “neither / uncertain” option. Include the 10→5 swap, a traced
   vessel, a capsule mimic and a nearby wrong branch. Match organ, depth and
   display quality. Require an explicit reason for rejection. Unverified offsets
   stay exploratory. Withhold this challenge from the primary read.
5. **Stop at the comparison.** Keep both reads and the challenge separate.
   Do not infer progression, change treatment, assign blame or modify the
   source annotation. No trial, new runtime or acquisition is selected.

### Decision and scoring rules

| Evidence at the time of reporting | Permitted conclusion |
| --- | --- |
| Locked mark matches the same focus and the paired anatomy supports identity | Recognized on baseline-only read |
| No correct locked mark, but a discrete focus persists across native slices or an orthogonal view, anchors agree, and the strongest mimic is excluded | Visible in retrospect |
| Corresponding tissue is covered, local contrast and resolution are adequate, and documented search finds no convincing match | No convincing prior correlate |
| Location, phase, coverage, identity or a mimic remains materially uncertain | Indeterminate, with the reason |

Keep **recognition** as a reader-specific flag and **visibility** as a separate
reference field. A baseline miss followed by a match changes the flag, without
changing the reference. For a doubtful finding like 8 allow qualified wording
within the indeterminate category until adjudicated. A reader may challenge a
source identity with evidence. Hold the dispute out of binary scoring pending review.

- Primary result per patient is the count of supported statements over all
  independently adjudicable liver cues. Require compatible wording, the correct
  site and adequate evidence. Report unsupported definite revisions, false
  interval claims on persistent controls, and abstentions separately. Abstaining
  on a decidable cue earns no correct call. On unresolved cues report how often
  readers assert certainty, outside the accuracy denominator.
- Also report baseline recovery, additional valid cued recoveries, distinct
  persistent identities matched against hidden masks, duplicate assignments,
  and false acceptance per verified wrong-site challenge. Show numerators and
  denominators by organ and size. A point outside a mask prompts review of
  identity before clinical interpretation. Never count missing data as a miss.
- Before evaluation, test a correct adjudicated answer, always-new, always-prior,
  all-indeterminate, a duplicate 5→5 and 10→5 assignment, and a registration-only
  answer. A valid rubric must expose the distinct errors. If independent readers
  cannot settle a cue, preserve the disagreement. If no cues are adjudicable,
  stop with a feasibility result. No aggregate model score is available here.

## Evidence boundary and recovery

The [earlier task](../experiments/longitudinal-ct-case02-astra-medium/protocol.md)
gave both cleaned CTs at once without locations or reports and requested instance
masks, events and a report. The [saved result](longitudinal-ct-case02-astra-medium.md)
matched 3/22 instances and 2/15 events against private references. Its reported
vessel exclusion at follow-up (190,235,536) falls in label 14. That makes the
mimic worth testing. It settles neither the anatomy nor prior visibility.
Comparison is **diagnostic** only. The old task has no locked baseline and the
current review uses privileged information. All original scores remain unchanged.

The [source study](https://www.nature.com/articles/s41597-026-07466-y)
describes expert review. The [retained v3 source review](../examples/longitudinal-ct-case02-selection.md)
records clinical report access during annotation. A source-new event is a dataset
association. It provides no manual prior negative. [Reader variability and
confirmation bias](https://pubmed.ncbi.nlm.nih.gov/39112819/) motivate the blind
lock. This research endpoint does not apply [RECIST response rules](https://recist.eortc.org/recist-1-1/).

[Evidence manifest](evidence/longitudinal-ct-prior-visibility.json)
· [Seven source hashes](../examples/longitudinal-ct-case02-selection.json)
· [Analysis recipe](../methods/longitudinal-ct-case02/prior_visibility.py)
· [Idea and scope](../ideas/longitudinal-ct-correspondence.md#was-the-finding-already-visible-2026-12-28)

From the repository root, use an existing Python environment with NumPy, SciPy,
NiBabel, Matplotlib and Pillow. The recipe checks all seven hashes, reads the raw
case, and requires a fresh destination. The linked figures are local. To reproduce
them on a checkout with the raw data but no existing atlas, run

```sh
MPLBACKEND=Agg .venv-br037/bin/python groups/longitudinal-reading/methods/longitudinal-ct-case02/prior_visibility.py .local/longitudinal-ct-prior-visibility
.venv/bin/med evidence check groups/longitudinal-reading/findings/evidence/longitudinal-ct-prior-visibility.json
```

On this checkout use a different empty **path that does not yet exist** for a
repeat. The manifest pins the original experiment. The separate local measurement
file SHA-256 is `7678f87217d385e47e2021648fea5aaeb82a5d2f2894d2dfaa7f76ad9215d662`.
Figures are selected crops and reformats from [Longitudinal-CT v3](https://fdat.uni-tuebingen.de/records/qe950-g4h94),
Küstner, Peisen, Gatidis and collaborators, University Hospital Tübingen,
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Keep scans and
derived images local. The text and measurements in the tables stand alone.
