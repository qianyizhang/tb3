"""Create sparse liver contours using the local LiteMedSAM adapter, no lesion inputs."""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import anatomy_field as field
import nibabel as nib
import numpy as np
from PIL import Image

# Manual upper-exclusive native i,j boxes on the axial CT survey, HU -130..180.
BOXES = {
    "BL": dict(
        zip(
            range(375, 460, 5),
            [
                [111, 222, 157, 305],
                [104, 189, 168, 325],
                [102, 180, 184, 336],
                [102, 176, 233, 350],
                [101, 168, 305, 360],
                [99, 168, 320, 365],
                [96, 170, 327, 372],
                [96, 171, 330, 372],
                [96, 176, 340, 373],
                [97, 179, 341, 373],
                [98, 182, 339, 371],
                [101, 186, 326, 363],
                [107, 192, 272, 357],
                [113, 197, 246, 352],
                [116, 203, 239, 340],
                [132, 215, 234, 326],
                [149, 232, 217, 298],
            ],
            strict=True,
        )
    ),
    "FU": dict(
        zip(
            range(498, 570, 4),
            [
                [93, 191, 142, 283],
                [90, 167, 154, 304],
                [88, 151, 171, 310],
                [83, 143, 215, 312],
                [82, 139, 296, 326],
                [80, 138, 305, 329],
                [80, 140, 311, 335],
                [80, 143, 317, 338],
                [79, 148, 327, 346],
                [78, 152, 332, 346],
                [78, 156, 323, 344],
                [79, 158, 312, 344],
                [82, 159, 283, 338],
                [85, 162, 248, 337],
                [90, 162, 236, 332],
                [101, 166, 228, 318],
                [114, 181, 223, 308],
                [130, 199, 209, 289],
            ],
            strict=True,
        )
    ),
}


def load_ct(visit):
    path = field.ROOT / f"bcbe3365e6_{visit}_img_00.nii.gz"
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != field.HASHES[visit]:
            raise ValueError(f"CT hash mismatch: {visit}")
    return np.asarray(nib.load(path).dataobj)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=False)
    for visit, boxes in BOXES.items():
        ct = load_ct(visit)
        for k, box in boxes.items():
            base = out / f"{visit}-{k}"
            base.mkdir()
            gray = np.clip((ct[:, :, k].T.astype(float) + 130) * 255 / 310, 0, 255).astype("uint8")
            Image.fromarray(gray).save(base / "ct.png")
            (base / "box.json").write_text(json.dumps([box]))
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "src/tb3_medical/skills/litemedsam/scripts/segment.py",
                    "--runtime",
                    ".local/sam-lite-bench-20260921",
                    "--device",
                    "cpu",
                    "--image",
                    str(base / "ct.png"),
                    "--boxes",
                    str(base / "box.json"),
                    "--output",
                    str(base / "seg"),
                ],
                check=True,
            )


if __name__ == "__main__":
    main()
