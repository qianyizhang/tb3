# Five independent CT reads compared with a single dated series read

[New protocol](../experiments/ct-series-read-v1/protocol.md) ·
[Earlier four reads](ct-open-read-v1-results.md) ·
[Combined evidence](evidence/ct-series-read-v1-results.json)

## Outcome

Both new answers arrived and matched the preserved trial artifacts.
All six medical sessions earned 1 for delivery. There is no diagnostic score.

| Condition | Attempts | Model at high effort | Inputs |
| --- | --- | --- | --- |
| A–D individually | Four earlier reads | GPT-6 Astra | One native volume per session |
| E individually | attempt-e95119b7052f4f9f | GPT-6.3 Astra | One volume, same prompt |
| A–E jointly | attempt-587554dd6fc44b95 | GPT-6.3 Astra | Five volumes, dates and acquisition metadata |

The joint report separates the trajectories of pleural fluid and lung haze.
It describes an increase in bone density across the long gap in two sites
and distinguishes this from other dense sites visible throughout. It favors
dilated urine passages on both sides in the first two studies, closer to
both clinical reports than the single readers’ favored right cyst.

## Independent checks and qualifications

- The final three scans show a decreasing local near-water band behind
  the left lung. A separate right-lung block is less dense in D than C,
  then denser in E. The band check followed the joint report. The block
  check was already recorded. Neither measures total fluid or disease extent.
- The E and series readers placed a small anterior lung spot about 1.3 mm
  apart. The joint reader linked it across the last three scans. The local
  reviewer found a compact density at each site. Earlier correspondence,
  long-term stability and clinical significance remain unresolved.
- The E-only and joint readers placed another larger lung opacity about
  2.3 mm apart but in different lobes. Their rib and vertebral numbers
  differ by one despite close spatial agreement. Score location and
  anatomical labeling separately.
- All five solo reads and the joint answer named the right azygos variant.
  None singled out the reported right adrenal finding. Silence, a broad
  negative statement and a refuted diagnosis are distinct outcomes.

These are six reports of one selected training patient. Shared weights,
possible training exposure, different model versions, context, acquisition,
reporting priorities and time per study confound comparison. No clinical
history, previous answers, source reports or target hints went to the
solvers. The host review was unblinded. No diagnosis was adjudicated.

## Audit and recovery

The synthetic check (attempt-9bde1d1d1ea645c3) returned one image and
correctly named the shape. The first E launch (attempt-e606ecff411e4685)
failed before dispatch. Its collected observation is an infrastructure
error without a verdict, despite the wrapper returning success.
The successful E and joint traces contain 60 and 74 returned images.
One malformed session line for E and two for the series were excluded
from trace parsing. Public image-tool counts agree. Raw logs are intact.
The VM reported a full disk during final collection. The safety copy
and the collected longitudinal answer were byte-identical.

Open `.local/ct-longitudinal/five-scans.html` locally for the side-by-side
views, coordinates, measurements, original reports, answers and prompts.
Use `.local/ct-series-read-v1/evidence/` for receipt hashes and image
pointers. The original four-read report snapshot is in
`.local/ct-series-read-v1/pre-series/`. Private artifacts are excluded
from Git. The combined manifest includes the earlier attempts with the
updated dataset registry. The original evidence pin is unchanged.
