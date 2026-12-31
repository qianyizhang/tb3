# TopCoW 012 · Published references

**TopBrain now explicitly grades basilar occlusion on CTA.** This updates the source inventory used in the [contrast review](topcow012-interval.md). No basilar site is listed on MRA. The new labels establish what the reference says about each image. They cannot date the scans, identify a treatment or confirm recanalization.

The local atlas opens from `.artifacts/topcow012-atlas/index.html`. Use **Paired maps** to compare coverage, **Six markers** for the original site coordinates, **Vessel labels** for independent slice controls, **Circle of Willis** for graph structure and **Sources & limits** for provenance. Static captures in the same directory include `maps.png`, `sites.png`, `native.png` and `fenestration.png`. The [audit receipt](evidence/topcow012-atlas.json) pins the new sources and checks. All media and the complete file inventory stay local.

## Site-level supervision

[Yang et al., TopBrain December release](https://zenodo.org/records/25041249) supplies the [stenosis reference](https://topbrain2026.grand-challenge.org/stenosis-det-track/). Indices are native zero-based i, j, k along LPS+ axes. Site numbers refer to atlas display order. Percentage narrowing uses 1 minus the narrowed/normal diameter ratio.

| Site | Scan | Vessel | i, j, k | Published grade | Distance to nearest matching TB56 voxel center |
| --- | --- | --- | --- | --- | ---: |
| 1 | CTA | Basilar | 138, 174, 86 | Occlusion | 0 mm |
| 2 | CTA | Basilar | 137, 166, 104 | Occlusion | 0.50 mm |
| 3 | CTA | Left vertebral | 154, 194, 56 | Severe · 0.28/1.70 mm, 83.5% | 0 mm |
| 4 | CTA | Left vertebral | 165, 213, 8 | Occlusion | 0.71 mm |
| 5 | CTA | Left vertebral | 164, 220, 0 | Occlusion | 5.49 mm |
| 6 | MRA | Left vertebral | 287, 336, 6 | Severe · 0.70/2.80 mm, 75% | 0 mm |

Sites 2, 4 and 5 land in mask background. Site 5 is at the scan boundary. All are preserved unshifted. The JSON does not pair lesion endpoints or indicate the number of distinct clots. Both missing lists are empty. Absence from a grade list does not prove patency. The scopes of point grades and voxel masks differ.

## Anatomy and provenance

- [TopCoW training data](https://zenodo.org/records/15692630) provide two 3D images, 13-class masks, localization boxes and eight edge flags for [three tasks](https://topcow24.grand-challenge.org/2-tracks-3-tasks/). Both scans have six positive flags, with third A2 and right Pcom negative. The flags do not encode trunk continuity.
- [Musio et al., centerline companion](https://zenodo.org/records/17358162) flags fetal-type left PCA and left P1 fenestration on both scans. Each feature file includes three left P1 records. This adds a reference interpretation to the [branch audit](topcow012-discovery.md). These graphs derive from the original masks and cannot independently adjudicate every small connection. All 814 CTA and 977 MRA graph points round into the corresponding foreground in native coordinates.
- The [TopBrain 2025 training pair](https://zenodo.org/records/16878417) and [August 2026 release](https://zenodo.org/records/21972006) reuse the images. The newest TB56 masks retain the split CTA basilar extent and continuous MRA extent. Their arterial subset differs from TA36 at three CTA voxels and zero MRA voxels. Left SCA, right AICA and left AChA have MRA labels only. This does not establish anatomical absence in CTA.
- The [initial ACA review](topcow012-collaterals.md) remains open. The 244 added MRA voxels still have no TB56 foreground overlap. The frozen preservation result is unchanged.
- See the [TopCoW paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC13496301/) and [TopBrain preprint](https://www.medrxiv.org/content/10.64898/2026.05.28.26354312v1.full). The atlas audits six release records covering the official training archives and the centerline companion. All 59 relevant archive entries including shared documentation were accounted for using 41 distinct files. The previous truncated listing was superseded by a full central-directory check. No dated history, DSA or delayed series was found in these records. This is an assistant source audit, with no model launch, independent clinical review or public redistribution.
