"""Read-only check of staged solo and dated joint CT task directories."""

import argparse
import hashlib
import json
import math
import re
from datetime import date
from itertools import pairwise
from pathlib import Path

TECHNICAL = {"manufacturer", "device", "reconstruction_kernel"}
FIELDS = TECHNICAL | {"file", "study_date", "shape_xyz", "spacing_mm_xyz"}


def regular(path: Path) -> Path:
    if path.is_symlink() or not path.is_file() or not path.stat().st_size:
        raise ValueError(f"Expected a nonempty regular file at {path}")
    return path


def digest(path: Path) -> str:
    with regular(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def data_folder(task: Path) -> Path:
    data = task / "environment" / "data"
    if any(folder.is_symlink() or not folder.is_dir() for folder in (task, data.parent, data)):
        raise ValueError(f"Expected real task, environment and data directories under {task}")
    return data


def check_row(row: object, index: int) -> tuple[str, date]:
    error = f"Invalid studies.json entry {index}"
    if not isinstance(row, dict) or set(row) != FIELDS:
        raise ValueError(f"{error} (unexpected or missing fields)")
    name, day = row["file"], row["study_date"]
    if not isinstance(name, str) or not re.fullmatch(r"[A-Z]+\.nii\.gz", name):
        raise ValueError(f"{error} (use a neutral uppercase scan label)")
    if not isinstance(day, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
        raise ValueError(f"{error} (expected YYYY-MM-DD)")
    if any(not isinstance(row[k], str) or not row[k].strip() for k in TECHNICAL):
        raise ValueError(f"{error} (missing acquisition metadata)")
    for key in ("shape_xyz", "spacing_mm_xyz"):
        values = row[key]
        if not isinstance(values, list) or len(values) != 3:
            raise ValueError(f"{error} ({key} must have three values)")
        for value in values:
            if (
                type(value) not in (int, float)
                or (key == "shape_xyz" and not isinstance(value, int))
                or not math.isfinite(value)
                or value <= 0
            ):
                raise ValueError(f"{error} (invalid {key})")
    return name, date.fromisoformat(day)


def check(joint: Path, solos: list[Path]) -> list[str]:
    data = data_folder(joint)
    rows = json.loads(regular(data / "studies.json").read_text())
    if not isinstance(rows, list) or len(rows) != len(solos) or len(solos) < 2:
        raise ValueError("Need two or more exams and one solo task per manifest entry")
    exams = [check_row(row, i) for i, row in enumerate(rows, 1)]
    names = {name for name, _ in exams}
    if len(names) != len(exams) or {p.name for p in data.iterdir()} != names | {"studies.json"}:
        raise ValueError(
            "Expected unique joint files and only the declared scans plus studies.json"
        )
    if any(a[1] >= b[1] for a, b in pairwise(exams)):
        raise ValueError("Resolve tied or reversed dates before using the dated CT layout")

    prompt = digest(solos[0] / "instruction.md")
    if prompt == digest(joint / "instruction.md"):
        raise ValueError("Joint and solo instructions are identical")
    hashes = []
    for i, (task, (name, _)) in enumerate(zip(solos, exams, strict=True), 1):
        folder = data_folder(task)
        if {p.name for p in folder.iterdir()} != {"scan.nii.gz"}:
            raise ValueError(f"Solo {i} must contain only scan.nii.gz in its data directory")
        if digest(task / "instruction.md") != prompt:
            raise ValueError(f"Solo {i} has a different instruction")
        sha = digest(folder / "scan.nii.gz")
        if sha != digest(data / name):
            raise ValueError(f"Solo {i} does not match the corresponding joint scan")
        if sha in hashes:
            raise ValueError(f"Solo {i} repeats an earlier scan")
        hashes.append(sha)
    return hashes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--joint", type=Path, required=True, help="Joint task directory")
    parser.add_argument(
        "--solo", type=Path, nargs="+", required=True, help="Solo tasks in date order"
    )
    args = parser.parse_args()
    try:
        hashes = check(args.joint, args.solo)
    except (OSError, ValueError, OverflowError) as exc:
        parser.exit(1, f"Input check failed: {exc}\n")
    print(json.dumps({"exams": len(hashes), "medical_reads": len(hashes) + 1, "sha256": hashes}))


if __name__ == "__main__":
    main()
