"""Validate this local replay and exercise the locked measurement boundaries."""

import json
import sys
from pathlib import Path

import numpy as np
from paired import Exam, compare_times, region, require, split, threshold


def checks():
    b = np.full((35, 35, 35), 100, dtype=float)
    y = {0: b, 2: b.copy(), 5: b.copy()}
    scan = Exam(1, np.zeros(3), np.ones(3), y, np.array([0, 100, 200, 500]), {})
    other = Exam(2, np.zeros(3), np.ones(3), y, np.array([0, 100, 241, 500]), {})
    require(not compare_times(scan, other), "timing gate")
    try:
        region(scan, np.zeros(3, int), np.full(3, 20), np.zeros(3), np.zeros(3))
    except ValueError as e:
        require("truncated" in str(e), "unexpected crop error")
    else:
        raise AssertionError("unsafe crop")
    r = region(scan, np.full(3, 10), np.full(3, 25), np.full(3, 60), np.full(3, 15))
    # Bare contact, then a corner-only continuation.
    m = np.zeros_like(r.box)
    m[9, 12, 12] = True
    require(not split(r, m)[2].any(), "edge contact alone")
    m[8, 11, 11] = True
    require(split(r, m)[2].sum() == 1 and not split(r, m, 1)[2].any(), "connectivity")
    y[2][15:18, 15:18, 15:18] = 170
    require(not threshold(r)[0].any(), "late positivity")
    y[5][:] = 110
    require(threshold(r)[0].sum() == 27, "inclusive enhancement threshold")
    require(not threshold(r, percent=71)[0].any(), "below threshold")


def verify(out):
    rows = [json.loads((out / f"V{i}.json").read_text()) for i in range(1, 5)]
    require([x["original"]["source_n"] for x in rows[:2]] == [3643, 6721], "reference replay")
    for i, row in enumerate(rows, 1):
        require(row["visit"] == i and len(row["hashes"]) == 4, "input identity")
        require(row["comparable"] and row["registration"]["reliable"], "inconclusive transfer")
        p = row["primary"]
        require(abs(p["cross"] + p["contained"] - p["far"]) < 2e-6, "distant partition")
        for zones in row["neighborhoods"].values():
            require(abs(sum(zones) - p["far"]) < 1e-6, "neighborhood mass")
        if i > 2:
            print(
                "Visit",
                i,
                "target objects",
                len(row["focus"]["objects"]),
                "less distant volume",
                p["far"] < rows[1]["primary"]["far"],
                "crossing share ≥ 25%",
                p["share"] is not None and p["share"] >= 0.25,
            )
    print("Boundary tests and four-visit replay checks passed.")


if __name__ == "__main__":
    checks()
    verify(Path(sys.argv[1]))
