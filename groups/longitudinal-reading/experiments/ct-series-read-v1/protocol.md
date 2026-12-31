# Independent and longitudinal CT reading

The user requested two new separate uncued GPT-6.3 Astra high sessions.
Keep the four earlier GPT-6 Astra high attempts unchanged. Hazel gets only
the previously withheld exam and the original single-exam instruction.
Oak receives all five original volumes, study dates, device, manufacturer,
reconstruction kernel, dimensions and voxel spacing. Neither receives
findings, reports, review points, patient identifiers, hints or prior reads.

Use the same internal solver network and isolated verifier as the
[first pilot](../ct-open-read-v1/protocol.md). Verify the updated client
and model with a synthetic image before inference. One hour per medical
attempt, two CPUs, 3 GiB for one study and 4 GiB for five. Inspect native
images and final text locally after capture. The delivery verifier awards
one for a regular report with at least 80 stripped characters.

Compare named findings, locations, change direction and uncertainty
separately. Check additions and contradictions against private source text
and local measurements. A silent report does not establish absence.
Selection, model versions, input count and context differ. This single
patient cannot measure the causal effect of comparison or clinical accuracy.

## Inputs and audit

The user authorized selected A–E CT views, measurements and the dated
technical data for these reads to OpenAI Codex, with no clinical text or
source IDs. The user accepted the model change. E uses the exact
[single-exam prompt](../ct-open-read-v1/protocol.md). The joint instruction
is reproduced below.

```text
Independently read the five CT examinations of the same patient in /app/data. Study dates and acquisition metadata are in /app/data/studies.json. Inspect the images visually and use any local numerical or imaging tools you find useful. Write a comprehensive longitudinal report in English covering the examinations and comparing them over time. Include your findings, impression and limitations. Distinguish observations from interpretations and state uncertainty where appropriate.

Support each focal observation with the study and a location in the original volume, using zero-based NIfTI voxel indices (x, y, z) or a slice range. Save your report as /app/answer/report.md. Work only from the provided examinations and metadata. No outside lookup.
```

CT-RATE v2 volumes were compared byte for byte after decompression.
The five-study package contains A through E under neutral filenames and
a JSON table with scanner metadata and released StudyDate. All single
exam sessions receive only scan.nii.gz. Both new tasks used Codex 0.180.0,
the existing model-only transport and separate offline verifier. The
synthetic circle test verified tool image delivery and a shell-written
answer. An initial standalone startup had no fresh model catalog.
The wrapper finished but the collected observation was an infrastructure
error with no model turn. Keep it separate from the medical reads.

Private prelaunch input ledger SHA-256
`728b93eac92b8a380cedc14a39f7d6a29fe97299d89eb199fee666bfb639d160`.
Preserve original answers and receipts under `.local/ct-series-read-v1/`.
The dated comparison uses the existing 14 views and explicitly identifies
any further, post-read checks. Clinical labels and original scores stay intact.
