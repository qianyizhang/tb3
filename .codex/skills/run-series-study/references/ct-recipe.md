# One-volume CT study

Example request for a fresh series, with the study identifier supplied by
the user and source permissions established for that study:

> Use $run-series-study on the selected CT-RATE series. Run one blinded
> read per matched exam and one joint read at GPT-6.3 Astra high.
> Use the original uncued design and include the trajectory audit.

For CT-RATE join by full volume name, exclude flagged non-chest files and
inspect actual coverage. Group by patient and exam before selecting the
reconstruction. Prefer matching scanner, kernel and slice spacing. Distinguish
spacing from section thickness. Order by StudyDate, not filename. Verify
official digests, suppress identifying headers and check native data after
packaging. Never forward source credentials to a mirror.

## Replication prompts

Use the same prompt for every solo. Change only the count in the joint
template. A different reporting requirement, such as an exhaustive lesion
inventory, belongs in a separate condition.

**Solo**

> Independently read the entire CT examination in /app/data/scan.nii.gz. Inspect the images visually and use any local numerical or imaging tools you find useful. Write a comprehensive report in English covering what you find throughout the volume. Include your findings, impression and limitations. Distinguish observations from interpretations and state uncertainty where appropriate.
>
> Support each focal observation with a location in the original volume, using zero-based NIfTI voxel indices (x, y, z) or a slice range. Save your report as /app/answer/report.md. Work only from the provided examination. No outside lookup.

**Joint**

> Independently read the {count} CT examinations of the same patient in /app/data. Study dates and acquisition metadata are in /app/data/studies.json. Inspect the images visually and use any local numerical or imaging tools you find useful. Write a comprehensive longitudinal report in English covering the examinations and comparing them over time. Include your findings, impression and limitations. Distinguish observations from interpretations and state uncertainty where appropriate.
>
> Support each focal observation with the study and a location in the original volume, using zero-based NIfTI voxel indices (x, y, z) or a slice range. Save your report as /app/answer/report.md. Work only from the provided examinations and metadata. No outside lookup.

For replication, use the prior diagnostic file check (regular non-symlink
report, at least 80 stripped characters). Confirm blind isolation separately.

## Check the packages

Pass prepared task directories in chronological order. The [read-only
checker](../scripts/check_inputs.py) checks the staged data directories,
solo prompt equality, date order and paired bytes. The joint manifest is
a JSON array, one record per date. Use neutral labels such as A.nii.gz.
The fields are `file`, `study_date` (YYYY-MM-DD), `manufacturer`, `device`,
`reconstruction_kernel`, `shape_xyz` and `spacing_mm_xyz`. Validate values
against source metadata and image headers separately. No directory check can
verify anatomy, mounts, verifier isolation or the live container.

Example for three scans with a shared private root and opaque case IDs:

```sh
python3.12 .codex/skills/run-series-study/scripts/check_inputs.py \
  --joint "$root/atlas/task" --solo "$root/oak/task" "$root/elm/task" "$root/fir/task"
```

## Preview the medical queue

Use the actual approved values. This example assumes diagnostic scope, two
workers and zero retries. It only previews. Keep the toy in a separate batch.
The private profile comes from the launch rulebook. Use the project's active
environment. The case IDs must match the experiment's tasks exactly.

```sh
uv run med batch "$experiment" --id "$batch" \
  --case oak --case elm --case fir --case atlas --jobs 2 \
  --preflight-retries 0 --transport-retries 0 \
  --model "$model" --effort "$effort" --diagnostic \
  --harbor "$harbor" --agent-env-file "$profile"
```

Verify four distinct cases and task digests, model, effort, budgets and
route before adding `--execute` to that command for an authorized launch.
Keep auth staged through all workers. Monitor with
`med batch status --id "$batch"`. For recovery use the rulebook and the
original settings.

## Compare without changing the task

For the prior exploratory point endpoint, select visible centers before
unsealing. Match compatible same-exam native triples one-to-one within
12 mm in physical 3D, repeat at 8 mm and inspect alternate anatomical
matches. Distinguish a point that permits a reviewer to reconstruct a link
from a reader's explicit longitudinal claim. Check the trajectory for every
unmatched observation. Record attempt ID, trace line, original delivered
panel, strongest observable action and final report line. Leave recognition
unknown where only an automated candidate or image return survives.
