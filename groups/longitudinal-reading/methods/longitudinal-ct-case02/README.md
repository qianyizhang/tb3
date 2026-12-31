# Second CT case: source-driven selection and one isolated attempt

[Selection review](../../examples/longitudinal-ct-case02-selection.md) ·
[Protocol](../../experiments/longitudinal-ct-case02-astra-medium/protocol.md)

The second case retained the v2 prompt and v1 scorer. Only the patient
and private reference changed. The original data remain under
`.local/longitudinal-ct-case02/`. See [ownership and retirement](../README.md).

## Selection and audit

1. `screen.py` verifies 300 cached v3 CSVs by ZIP size/CRC, deduplicates event
   destinations, records criteria/candidates and chooses a patient. It requires
   the retained v3 ZIP index and metadata; no model output is read.
2. `acquire.py` rechecks the live pinned release identity and retrieves just seven
   selected ZIP members with bounded HTTP 206 ranges, size/CRC and SHA-256 checks.
   It can safely reuse matching downloaded members without rewriting old receipts.
3. `review_case.py` checks native geometry, source IDs/volumes, inter-label contact,
   connectivity and edges, then renders author-only CT/GT views. Author inspection
   is recorded in `review/acceptance.json`; it is not clinical adjudication.
4. Preparation removed CT text and extensions, verified voxels and affines,
   and isolated the two inputs. Oracle and no-op controls preceded one read.
   `audit.py` inspects the retained execution evidence without dispatch.

`profile.py` regenerates the native-volume profile from the retained geometry
receipt. It is an author-only illustration, never a solver input.

No runtime or pretrained model was installed. `.venv-br037` supplies existing
NumPy, SciPy, nibabel, requests and Matplotlib; `.venv` supplies the common CLI.
A Git clone alone does not contain raw CTs, images, freeze or results. These local
recovery dependencies and the acquisition procedure are explicit; fresh-machine
portability was not established. The full 51 GB archive MD5 is unverified because
only selected members were downloaded. A preliminary Dockerfile base-reference
syntax failure occurred before controls and was corrected using the verified
local tag; it is an author setup event, not a model outcome.

## Completed evidence

The single model attempt `attempt-92800845745342f4` completed normally on the
recorded digest. `analyze.py` replayed its frozen scorer exactly, computed the
predeclared size strata, and rendered all 22 reference-region comparisons.
It refuses an existing output directory and never changes task or answer bytes.
[Result and bounded trace interpretation](../../findings/longitudinal-ct-case02-astra-medium.md).
The observable report's exclusion coordinates were checked directly on native GT;
exact points, source hashes and survey requests are retained in the result evidence.
All original task/reference/result artifacts remain local and immutable.
