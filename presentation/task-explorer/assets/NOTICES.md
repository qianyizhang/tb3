# Task Explorer preview image notices

The two BR-030 PNGs are exact copies of previously rendered local files.
See the accompanying [manifest](manifest.json) for hashes, original paths and roles.
The original review at revision d4adcf97 also covered seven external survey
previews retired from this collection. Their dataset receipts remain unchanged.

## Internal vessel brief: br030-input.png and br030-helpers.png

CTA attribution: Xiaowei Xu and collaborators, ImageCAS, case 1.
Source: https://www.kaggle.com/datasets/xiaoweixumedicalai/imagecas
Paper: https://arxiv.org/abs/2211.01607
The retained BR-030 source receipt checked 2026-09-16 records the source listing's
Apache License 2.0 declaration: https://www.apache.org/licenses/LICENSE-2.0 .
The full official license is retained in `Apache-2.0.txt` beside this notice and
is directly included in this brief's Sources panel.

Supplied prediction attribution: Bransby et al., ImageCAS-X. Released CAS-Net
checkpoint and published full-volume preprocessing, mirroring and component
filtering; no artificial gaps or bridges were added.
Release: https://doi.org/10.5281/zenodo.21887809
Paper: https://arxiv.org/abs/2608.30404
Source declarations retained in BR-030: ImageCAS-X data CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/ ; code MIT. Source code and weights
are not redistributed with these previews.

Derivation: coronal native slice at J=130 through the supplied review marker;
HU window [-100, 700] and physical-aspect display resampling. RAS X increases
rightward and Z upward. `br030-input.png` shows the source CTA.
`br030-helpers.png` overlays the unedited supplied prediction in green, the
supplied 8 mm editable sphere in gold and projected route anchors in blue.
TB3 authored these views. They read no scorer reference or agent output and do
not establish full 3D connectivity. Exact provenance remains in
`groups/tubular-anatomy/presentation/briefs/br030-visuals.json` and
`docs/evidence/br030-sources.json`.

The existing `coronary-cpr.png` post-run preview is retained separately under
`groups/tubular-anatomy/presentation/figures/`, with the ImageCAS / ImageCAS-X
attribution and terms recorded in `presentation/assets.json`. It is the
Terra package's curved coronary CT display after author distance-metadata
correction. The correction did not change CT sample values or the original
failed outcome; its display aspect is explanatory rather than a physical scale.
