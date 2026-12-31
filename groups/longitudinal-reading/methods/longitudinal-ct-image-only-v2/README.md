# Revised CT instructions and conditional localized diagnostic

Only the whole-volume instructions changed from v1. The two images and
private evaluator were held fixed. See the [protocol](../../experiments/longitudinal-ct-v2-astra-medium/protocol.md)
for the conditional diagnostic and the [method index](../README.md) for ownership.

The whole-volume read had a two-hour limit and no retries. The separate
localized read supplied candidate locations after the omission trigger.
`audit.py whole-volume` reads completed artifacts only.

## Completed study and retained analysis

Both selected model attempts and their oracle/no-op controls completed on
2026-09-22. [Results](../../findings/longitudinal-ct-v2-and-localized.md).
Do not rerun dispatch as a maintenance or verification action. Fresh generation
requires a new destination/experiment and an intentionally selected trial.

The localized task supplied candidate centers without diagnoses for the
preselected missed group. It retained the exact v1 scorer as `base_score.py`.
The separate `recognition_score.py` adds independent
judgment validation and positive-reference acceptance. Negative candidates are
absent, so specificity is undefined. `check_recognition_score.py` exercises six
meaningful judgment-contract cases against the prepared scorer.

`analyze_attempt.py SETTING` independently invokes the saved frozen scorer,
requires exact equality or at most 1e-12 numeric difference, measures GT coverage
and creates native comparison figures. Both actual replays matched exactly. It
refuses to overwrite an existing analysis directory. Residual low coverage in a
localized analysis does not authorize any further dispatch. Original analyses,
model artifacts and detailed trace audits are under
`.local/longitudinal-ct-image-only-v2/{whole-volume,localized}/`.
The [retained evidence summary](../../findings/evidence/longitudinal-ct-v2-and-localized.json)
records hashes and exact observable localized trace statements.

The analysis environment is the existing `.venv-br037`, with NumPy, SciPy,
nibabel and Matplotlib. No new runtime or pretrained model was installed.
The task freeze, CT inputs, Docker images and `.local` outputs must be retained
to reproduce locally; a Git clone alone does not contain those large artifacts.
Historical preparation required retained v1 artifacts and pinned local images.
Portable recovery on a fresh machine was not established in this study.
