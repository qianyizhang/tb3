# Independent image-only CT reading without target cues

## Question and boundary

User authorized four fresh, separate reads of selected exams A–D from one
CT-RATE training patient. This is a diagnostic discovery pilot distinct from the
historical BR-018 proposal. Each reader gets one full native v2 volume and
neutral instructions. No source identifier, previous read, clinical prompt,
reader checklist, report, mask, model output, selected slice or target is supplied.
Keep E and prior report-guided review private. Data and case mapping stay local.

## Execution and review

Use a synthetic image transport check first. Use the same isolated image runtime,
a model-only proxy and a separate offline delivery verifier. One Codex session
per case, high effort, one hour per case. Freeze inputs independently. A file
delivery pass only means the answer arrived. Preserve the original reads before
review. Evaluate spontaneous mentions separately from localized evidence.
Record additional observations from each read before comparing them with source
text and selected images. A description without a name can support localization.
Silence is not evidence of absence. No post-hoc prompts or medical retries.
These four related exams cannot estimate clinical accuracy.

## Reproduction and controls

The user explicitly authorized sending selected views and measurements to
OpenAI Codex for these four reads. Cases birch, cedar, maple and willow are
separate solver environments. Each receives one file named
`/app/data/scan.nii.gz`. The host rewrapped gzip to suppress the original
filename and timestamp and checked that the decompressed NIfTI bytes matched.
The source headers have no extensions or free-text descriptions. The private
package mapping, hashes and interpretation criteria are under
`.local/ct-open-read-v1/`. Never mount that directory or this checkout in the
solver. Keep the fifth scan, the source reports and review crops outside.

The solver instruction for all four reads was identical.

```text
Independently read the entire CT examination in /app/data/scan.nii.gz. Inspect the images visually and use any local numerical or imaging tools you find useful. Write a comprehensive report in English covering what you find throughout the volume. Include your findings, impression and limitations. Distinguish observations from interpretations and state uncertainty where appropriate.

Support each focal observation with a location in the original volume, using zero-based NIfTI voxel indices (x, y, z) or a slice range. Save your report as /app/answer/report.md. Work only from the provided examination. No outside lookup.
```

The first synthetic attempt was rejected by the provider for model
availability. A separate synthetic attempt with `openai/gpt-6-astra` at high
effort returned an image to the reader, wrote the correct shape by shell and
passed the separate verifier. Use this latter model setting for all medical
reads. The image runtime includes nibabel, NumPy, SciPy and Pillow. Each main
container has 2 CPUs, 3072 MiB and an internal network with an allowlisted
model transport. At most two sessions run concurrently. The independent
verifier has no network and checks at least 80 stripped characters in a
regular, non-symlink answer file. A delivery fixture is not a clinical oracle.

The primary review question is whether a reader independently reports the
previously localized azygos fissure or equivalent anatomy. Look for the
named structure, an explicit description or a specific localization. Keep
those levels separate. Secondary review inventories other observations,
including material disagreements and findings not named in the corresponding
source. The study cannot exclude training exposure or determine the cause of
an unmentioned finding. Repeating a read after revealing its target would be
a different condition.
