# Four independent breast MRI reads and one dated comparison

Does a dated reading explicitly link enhancing sites that a reviewer could
recover from four isolated reports? Do the readers distinguish a change in
measured span from a change in enhancement? This exploratory study revisits
one previously investigated case from the [MRI discussion](codex://threads/01a2bc66-93dd-7f90-b5f6-f9ff2b359781).
The reviewer knows prior hypotheses. Label the image review retrospective.

## Inputs and isolation

Use the four released studies of one participant from the
[I-SPY2 receipts](../../../../datasets/ispy2.json) and the
[BR-037 reconstruction](../../../../docs/research-rounds/BR-037-longitudinal-reading.md).
Keep the private source map, images and outputs in the local workspace.
The original first-two-visit condition and withheld evidence remain intact.

Each exam has 51 individual localizer planes, IDEAL water and fat volumes
and all eight dynamic volumes. Keep separate native grids and the measured
acquisition offsets. The interval from the first to second dynamic volume
ranges from 118 to 166 seconds. Match by anatomy and phase timing across
exams. Do not assume equal contrast timing, coverage or voxel positions.

Four fresh sessions get identical neutral instructions and one exam each.
A fifth receives the same bytes grouped by exam, released dates and a request
to link observations across time. Withhold case identifiers, historical
reports, study hypotheses, annotations and outcome information. Run a
separate synthetic image check before any medical read. The offline verifier
accepts a regular, non-symlink report of at least 80 stripped characters.
It only establishes delivery.

## Assessment before opening answers

Lock a native image inventory with centers, neighboring slices, landmarks,
competing matches and uncertainty. Record site count and visible site–date
count separately. Keep later discoveries outside the original denominators.
Compare pooled solo mentions, reconstructable links and explicit joint links.
Check points against the same anatomical structure within 8 mm in native
physical space, with 5 mm as a sensitivity check. Record ranges separately.
For each gap inspect returned images, candidate lists, measurements and final
language. Image delivery alone cannot establish recognition.

Compare phase, plane and boundaries before comparing spans. Separate source
functional volume from anatomical extent. The raw diameter units remain
unresolved. No complete adjudicated lesion inventory is available. The joint
reader has one time budget for four exams. This selected case cannot establish
clinical accuracy or the causal effect of access to the series.

## Execution and outcome

The user authorized private OpenAI processing of all four visits in this
[new study](codex://threads/01a2c54a-173b-7dc0-ad1c-8498ddc6f2d4).
Use GPT-6.3 Astra high with 3,600 seconds per medical read. One synthetic
qualification had 240 seconds. Both retry limits were zero. One worker ran
the cases serially with 3 GiB per solo and 5 GiB for the series. All five
reports and the qualification passed delivery on their original attempts.

The [comparison](../../findings/mr-series-v1-results.md) records the selected
points and explains the opposing early volume changes. See the private
ledger and standalone report under `.local/mr-series-v1/`. No follow-up
or publication is authorized by this protocol.
