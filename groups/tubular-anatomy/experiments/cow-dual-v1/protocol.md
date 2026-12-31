# Does mapping both networks reduce arterial calls on veins?

One diagnostic read on the same selected [TopCoW 2024](https://zenodo.org/records/15692630) training pair 012, authorized by the [user](codex://threads/01a2c7b1-8bf1-7f72-b81c-2acf447aa75e). The host knows the [previous result](../../findings/cow-scratch-v1-results.md) and [venous conflicts](../../findings/cow-scratch-v1-reference-audit.md). The isolated solver receives neither.

| Condition | Comparison with [cow-scratch-v1](../cow-scratch-v1/protocol.md) |
| --- | --- |
| Fixed | Byte-identical de-identified full native CTA and MRA, modality and grid, no verified order. Local image and code tools only. No prior results, supplied landmarks, registrations, crops, masks, atlas, outside retrieval or pretrained models. New opaque case ID. |
| Changed | Reconstruct both networks in each single-channel native integer map. Keep arterial IDs 1–36, add generic vein and sinus IDs 37–48, ask about vessel type uncertainty. Same alignment and report requirements. No case-specific hints. |
| Route | GPT-6.3 Astra high on the previous private route, one worker, 3600 s agent limit, zero preflight or transport replacements. Unchanged solver and offline verifier, previously qualified by the imaging toy and medical attempt-b220d73935b349bd. Fresh catalog check. |
| Scope | Private noncommercial analysis. Attribute Yang et al. [December TopBrain release](https://zenodo.org/records/25041249). Commercial use requires owner permission. No distribution of study payloads. |

## Locked comparison

Seal every returned file against the new attempt before inspection. The verifier checks report delivery only. Validate integer ranges, native shapes and affines against both sources. Retain partial outputs and errors, leaving missing or invalid scans unscored. Check exact classification, omission, reversed labels, new conflicts, absent targets and invalid grids on synthetic inputs.

Use the [original TB56 labels](../../findings/evidence/topcow012-atlas.json) for both runs in native space without resampling. The primary endpoint is the count and fraction of CTA reference vein/sinus voxels (37–48) predicted arterial (1–36). Track all 970 previous conflicts by reference class and new state (artery, vein with same or different name, blank). Count newly introduced conflicts elsewhere. Also measure the reverse error on arterial voxels. Count a decline as fewer arterial calls on known veins. Distinguish relabeling from abstention and report coverage losses alongside it.

Compare binary arterial recall, precision against marked vessels, Dice, same-ID Dice and components on each scan. For CTA report venous coverage, identity, per-class overlap and connectivity. Check the submitted transform on the same 16 graph pairs. The release README excludes venous supervision on MRA and external carotid classes 49–56 on CTA. MRA venous calls have no evaluable positive reference. Count them and inspect overlap with labeled arteries, without inferring a venous false-positive rate. Exclude 49–56 from both tasks. Keep provisional reference edits out of primary scoring.

Inspect selected native examples and public trace evidence. Retain outputs, cost assumptions and replay in `.local/cow-dual-v1/`. There is one stochastic attempt per condition with a changed prompt and more work under the same time ceiling. This comparison cannot isolate a causal effect, establish complete references, measure flow or provide clinical validation.
