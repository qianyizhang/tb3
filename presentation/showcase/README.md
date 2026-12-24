# Showcase figures

The [manifest](content.json) pairs selected inputs with recorded steps,
separate evaluation figures and links to the owning findings. The
[artifact policy](../../configs/artifact-policy.json) pins each retained raster
and its role. Agent images are compressed display copies. Step numbers identify
the source trajectory. A review frame is a later comparison. Use the linked
native trace or research record for coordinates and scores.

## Adding or replacing a figure

Keep each public figure under its task in `media/`, including charts and trace
posters. Use the round and recorded step in replay filenames, such as
`media/1a-rigid/br019-step-18.webp`. Keep shared group illustrations with their
group. Reference the same file wherever the figure appears.

Store one full-resolution display copy per figure. The current WebP copies use
the Pages encoder (quality 82, method 4) where it produced fewer bytes. Keep
smaller JPEG or PNG files as they are. Don't recompress an existing WebP.
The policy's `sha256` identifies the display copy. For converted figures,
`source_sha256` identifies the input before WebP encoding. Recorded replays
must match the original step and source hash in the linked native manifest.

The imaging-enabled build generates smaller gallery previews when useful.
Task details and enlarged views keep the full display resolution. Build outputs,
gallery thumbnails and offline review copies stay out of Git.

| Tasks | Source and display scope |
| --- | --- |
| 1A, 3A, 3B | [TotalSegmentator](../../datasets/totalsegmentator.json) small v2.0.1, CT s0915 and s1233. Preserve the image attribution (CC BY 4.0) and separate label notices. |
| 1B | [Learn2Reg LungCT](../../datasets/learn2reg.json), CC BY 4.0. The registered queries and search windows are selected views. |
| 2B, 2C | ImageCAS case 1 (Xu and collaborators) with ImageCAS-X annotations (Bransby et al.). See the [source and evaluation account](../../groups/tubular-anatomy/presentation/br042/report.md) for the separate Apache 2.0 and CC BY 4.0 declarations. |
| 3C | [ToothFairy3](../../datasets/toothfairy3.json), CC BY-SA 4.0. F018 is the target and F008 is the supplied example. |
| 4B | [HuBMAP kidney](../../datasets/hubmap-kidney.json), Zenodo 7729610 v1, CC BY 4.0. [CAMELYON16](../../datasets/camelyon16.json), AWS release, CC0. |

Existing group figures retain their [source records](../assets.json).
The [TotalSegmentator release](https://zenodo.org/records/10047263) is by
Jakob Wasserthal. See the [Learn2Reg release](https://doi.org/10.5281/zenodo.3835682),
[ToothFairy project](https://github.com/AImageLab-zip/ToothFairy),
[HuBMAP kidney release](https://zenodo.org/records/7729610) and
[CAMELYON on AWS](https://registry.opendata.aws/camelyon/) for the other
source credits. Display edits include windowing, cropping, annotations,
comparison layouts and compression. VerSe and ToothFairy3 adaptations retain
CC BY-SA 4.0.
Native players include the selected source bundle and license notices.
The dataset registry records terms as observed during research. Publication
requires checking the intended use and attribution against the selected releases.

## Local figures

The Pages build substitutes charts drawn from the recorded measurements for
the additional frames in 4C, 5A and 5B. The public dataset gallery reuses selected task and trace figures.
Records without a selected example show metadata and source links. Only the local
preview reads the additional snapshot catalogue. The [CT](../../datasets/longitudinal-ct.json),
[EchoXFlow](../../datasets/echoxflow.json), [EchoSlicer](../../datasets/echoslicer.json)
and [STRAUS](../../datasets/straus.json) records describe the source limits.
Keep these additional frames in the ignored directory `.local/showcase/`
under the relative names and hashes in `local_figures`. Preserve that directory
with the local research material. A clean checkout needs none of it to run
`make pages-check`.

## Trace replays

A Pages replay uses three recorded images per attempt, with the original step
numbers. The five input posters are the input views from the corresponding
native display projections. Each replay links its source manifest and original
story. The local preview also needs the native assets listed in those manifests.
It opens the native player with chapter notes and retains the recorded steps
as a fallback if the browser cannot load that resource.

- BR-019 uses Jakob Wasserthal's [TotalSegmentator](https://zenodo.org/records/10047263)
  CT crop and oblique section under CC BY 4.0.
- BR-026 uses a noncommercial research crop from Yang et al.,
  [TopCoW](https://zenodo.org/records/15692630). Preserve the
  [attribution and use restrictions](../../datasets/topcow.json).
- BR-030 uses the ImageCAS and ImageCAS-X sources above. The supplied CAS-Net
  mask and later repair have different roles.
- BR-039 uses the cropped VerSe sub-verse823 scan, Sekuboyina et al. and
  Liebl et al. (2021), [VerSe](https://github.com/anjany/verse), CC BY-SA 4.0.
- BR-037 uses [I-SPY2 / ACRIN 6698](https://doi.org/10.7937/TCIA.D8Z0-9T85),
  The Cancer Imaging Archive and [Li et al.](https://doi.org/10.1038/s41523-020-00203-7),
  CC BY 4.0. Step 18 retains the original erroneous side labels with a warning.

Source licenses apply to their respective views and adaptations.
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ·
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) ·
[Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0).
