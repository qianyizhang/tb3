# Seven separate reads and one longitudinal CT report

**The joint report made changes explicit but left one of 18 sampled sites
with a slice range only.** The seven pooled single reads supplied full
points for all 18. Both strategies located all seven selected candidates
on at least one date. One proposed link across dates has a competing match.

## Inputs and measure

This [diagnostic experiment](../experiments/ct-seven-v1/protocol.md) used
one selected CT-RATE training patient, seven complete examinations over
55 days and matched reconstructions. Each individual GPT-6.3 Astra high
reader received one scan. One fresh reader received all seven with dates
and technical metadata. All eight worked without clinical history, report
text, targets or previous answers. Each had a one-hour limit. Solver images
shared the pinned runtime. The joint and final D wrappers had distinct
preflight and transport controls. This was an exploratory comparison.

The host inspected sampled images and adjacent slices, selected seven
candidate tracks and froze review notes before reading answers or source
reports. Eighteen site–date pairs had a visible core. Explicit compatible
points in native zero-based NIfTI coordinates counted within 12 mm in
three dimensions. Repeating at 8 mm did not change the counts. All accepted
offsets were below 4 mm. Uncertain precursors and regional descriptions
were evaluated separately. A delivered file earned a mechanical pass only.

| Evidence | Seven individual reports pooled | Joint report |
| --- | --- | --- |
| Candidate sites localized at least once | 7/7 | 7/7 |
| Visible site–date pairs with full points | 18/18 | 17/18 |
| Sites with points on multiple dates | 7/7 reconstructed after reading | 6/7 explicitly linked with points |
| Unique sampled point matches | 1 | 0 |

## Interpretation

The joint reader separated an early episode of smooth lines and fluid that
largely cleared from the later emergence of rounded opacities, dense basal
patches and larger fluid layers. It connected two enlarging upper-lung
cores over four days. The pooled reports support those changes once aligned
by date. The joint G description named a denser anterior right focus at
z 175–184, covering the sampled z 178 without an x,y point. This is reduced
coordinate specificity, not a missed observation.

A right lower-lung link is less reliable. The E single reader separated
two candidates 24.3 mm apart. Matching from F back to E using surrounding
anatomy placed the estimated center 3.7 mm from the more compact candidate
and 20.7 mm from the joint reader's choice. Two other matching windows
favored the same neighborhood, but the main correlation was only 0.24.
Keep identity unresolved. This comparison was made after source reveal.

The final translated report mentions cavitation. The readers did not
confirm a convincing cavity. Tiny air spaces could be airways. The first
source report's left chest-wall measurement also remains unreproduced.
The source readers had different access to history. The translated text,
host-selected sites and automated checks are all imperfect references.
One patient and unequal reading budgets preclude clinical accuracy or causal
claims. Reopen with independent thoracic review, original series pointers
and clinical context before grading identity or disease.

## Evidence and recovery

The [manifest](evidence/ct-seven-v1-results.json) binds the local records.
The eight reports have 477 recorded image returns, which do not establish
exhaustive visual coverage. Delivery receipts, hashes, native views, private
source text and the standalone report remain under `.local/ct-seven-v1/`.
The initial seven answers remained unchanged when the eighth was added.

Eleven catalog failures preceded medical inference. One C turn and two D
turns timed out without reports during stream disruptions. The recorded
usage for the eight delivered and three interrupted medical turns totals
65,604,041 tokens across 719 calls. The active union of their launch
intervals was 3 h 36 min 17 s. At the checked [Standard API rates](https://developers.openai.com/api/docs/pricing)
this corresponds to an estimated USD 43.55, including USD 10.84 for the
interrupted turns. This excludes synthetic tests, catalog-only attempts
and unrecorded work. It is not an account charge. No change to shared
launchers or further medical runs follows.
