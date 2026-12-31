# Did mapping both networks reduce artery–vein confusion?

**CTA arterial calls on labeled veins fell from 970 to 33, while arterial coverage fell on both scans.** This is evidence of better vessel-type separation on one known pair. One stochastic attempt under each instruction cannot establish a general benefit or explain why other measures changed.

The [new protocol](../experiments/cow-dual-v1/protocol.md) adds a venous task to the [arterial reconstruction](cow-scratch-v1-results.md). Both readers received identical de-identified native images, the same 36 arterial names, local tools and one hour. The new reader also received 12 vein and sinus names. Neither saw masks, alignment, case identity, prior reports or the scored sites. The same private solver, verifier, GPT-6.3 Astra and high effort were used. Both passed the mechanical report check. This saved-output comparison is matched on common arterial endpoints, with an expanded task and the same time ceiling. No venous baseline was requested in the first run.

## What changed at the previous 970 conflicts?

The [original TB56 reference](topcow012-atlas.md) has 154,059 CTA vein and sinus voxels. The proportion called arterial fell from 0.630% to 0.021%, a 96.6% relative drop. This uses the published native labels, with no provisional edits. The [previous audit](cow-scratch-v1-reference-audit.md) located these conflicts before the new read.

| Published CTA structure | Old conflicts | Same vein | Other vein | Now blank | Still artery | New artery calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Right basal vein | 533 | 490 | 0 | 37 | 6 | 1 |
| Straight sinus | 312 | 301 | 0 | 2 | 9 | 0 |
| Left basal vein | 122 | 22 | 0 | 83 | 17 | 0 |
| Vein of Galen | 3 | 0 | 3 | 0 | 0 | 0 |
| Total | 970 | 813 | 3 | 122 | 32 | 1 |

Of the original conflicts, 83.8% now carry the exact venous name. The result is uneven. On the left basal vein the commonest change was omission. On CTA the reverse error affects 96 of 111,251 marked arterial voxels, including 42 left P3/P4 voxels called straight sinus. There are 129 two-way conflicts in the new map. The previous reader could only make one direction of error.

The CTA venous map covers 133,872 of 154,059 reference voxels, with 123,990 exact names among 168,698 submitted voxels. Vessel Dice is 0.830 and same-ID Dice 0.768. Its 29 face-connected components merge to one with diagonal neighbors. This does not verify a venous drainage graph.

## Arterial cost

| Measure | CTA arterial | CTA dual | MRA arterial | MRA dual |
| --- | ---: | ---: | ---: | ---: |
| Recovered reference voxels | 85,246 | 81,468 | 204,707 | 192,050 |
| Reference covered | 76.6% | 73.2% | 73.4% | 68.9% |
| Vessel Dice | 0.788 | 0.768 | 0.814 | 0.791 |
| Same-ID Dice | 0.738 | 0.703 | 0.762 | 0.719 |
| Components, 6 / 26 neighbors | 88 / 30 | 86 / 35 | 33 / 16 | 46 / 22 |
| Alignment RMS, 16 graph pairs | 0.863 mm | 0.884 mm | same pair | same pair |

Among previously recovered arterial voxels, 6,029 CTA and 15,487 MRA now have zero label, while only 44 and 197 switched to venous IDs. Gains elsewhere were 2,295 and 3,027. Most coverage loss therefore involves blank voxels. Naming also changed. Among published left M2 voxels, M3 assignments rose from 558 to 2,036 on CTA and from 2,972 to 6,150 on MRA. Both readers describe approximate segment boundaries. Basilar connectivity remained two CTA pieces and one MRA piece with diagonal neighbors.

**MRA has no venous reference.** The [December release](https://zenodo.org/records/25041249) applies IDs 37–48 to CTA only. Of 248,246 submitted MRA venous voxels, 437 overlap 278,811 labeled arterial voxels. All 437 involve posterior cerebral labels. This measures a conflict with marked arteries. It cannot measure venous recall or the rate of veins called arteries. External carotid classes 49–56 were outside both tasks.

## Inspect the evidence

Open `.local/cow-dual-v1/report.html` for selected native axial views, the original answers, exact prompts and usage. Amber marks arteries, cyan veins and a white ring the inspected voxel. Positions are zero-based NIfTI i, j, k. At CTA (124,238,135) the previous right P3/P4 becomes the reference right basal vein. At (175,196,125) an earlier left P1/P2 becomes blank. At (174,200,127) both the reference and earlier map call left P1/P2, while the new map calls left basal vein.

In attempt `attempt-9cc54790623645a9`, local `agent/codex.txt` line 204 defines venous paths. Lines 278 and 296 use a distance field from the reader's own CTA contours together with MR intensity. The new report describes independent signal checks and uncertain contacts. The MRA estimate is cross-scan assisted. The trace contains 293 returned images. Retrieval screening found local package listing and Git status checks, with no outside retrieval observed. This cannot exclude familiarity with public data.

The [joint evidence manifest](evidence/cow-dual-v1-results.json) pins both attempts. New seal SHA-256 `155e364f46a3e1003da51e43651093e07c276ce28cdc69dc873959a6e6b27737`. Both new uint8 maps match native geometry. The 96 reported volumes and 90 example positions agree with the submitted files. A second scorer reproduced the intersections and alignment distances. Agent time was 43m 30s versus 48m 43s previously. Using the same historical rate assumptions, estimated API equivalents were $19.20 and $22.07. Actual billing is unknown.

The host knew the prior results. Missing vessel extents, uncertain names and a single selected pair limit interpretation. No independent clinical adjudication, physiological inference or benchmark qualification.
