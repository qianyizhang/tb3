"""Verify frozen graph integrity, endpoint controls and sensitivity summaries."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from discover import chains, digest
from review import NAMES, PRIOR, RECEIPT, review, scenarios


def summarize(tests):
    data = {}
    for key in tests[next(iter(tests))]["controls"]:
        data[key] = "".join(str(int(t["controls"][key])) for t in tests.values())
    for key in NAMES:
        patterns = []
        for t in tests.values():
            contacts = t["cut"].get(key, [])
            patterns.append(
                "".join(
                    "X" if v["BA"] and v["Pcom"] else "B" if v["BA"] else "P" if v["Pcom"] else "o"
                    for v in contacts
                )
                or "."
            )
        data[key] = "".join(patterns)
    return data


def check(folder):
    result = review(folder)
    rows = scenarios()
    assert len(rows) == 32
    assert json.loads((folder.parent / "states.json").read_text()) == rows
    assert json.loads((folder.parent / "audit.json").read_text()) == json.loads(json.dumps(result))
    receipt = {"freeze_sha256": RECEIPT, "prior_sha256": digest(PRIOR), "scenarios": len(rows)}
    for mod, d in result.items():
        tests = d["tests"]
        summary = summarize(tests)
        assert len(tests) == 12 and summary["left"] == summary["acom"] == "1" * 12
        assert summary["right"] == "0" * 12
        assert summary["trunk"] == str(int(mod == "mr")) * 12
        assert all(v == (mod == "mr") for v in d["unthinned"].values())
        assert summary["shaft_to_pcom"].count("1") == (8 if mod == "mr" else 0)
        receipt[mod] = {
            "order": list(tests),
            "skeletons": summary,
            "unthinned": d["unthinned"],
            "widths": d["widths"],
            "prior_median_within_1mm": {
                key: round(float(np.median([t["within_mm"][key] for t in tests.values()])), 4)
                for key in next(iter(tests.values()))["within_mm"]
            },
        }
    receipt["ct"]["mapped_shaft_ijk_windows"] = result["ct"]["shaft"]
    assert max(x[-1] for x in result["ct"]["shaft"].values()) == 65
    # A closed diamond should not create a free end. A separate point must not join.
    deg, segments = chains(np.array([[0, 1, 0], [1, 2, 0], [2, 1, 0], [1, 0, 0], [8, 0, 0]]))
    assert deg == [2, 2, 2, 2, 0] and len(segments) == 1 and segments[0][0] == segments[0][-1]
    with TemporaryDirectory() as tmp:
        bad = Path(tmp)
        (bad / "freeze.json").write_bytes((folder / "freeze.json").read_bytes())
        (bad / next(iter(result["ct"]["tests"]))).write_text("changed")
        try:
            review(bad)
        except ValueError as exc:
            assert str(exc) == next(iter(result["ct"]["tests"]))
        else:
            raise AssertionError("Modified candidate accepted")
    return receipt


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1])), indent=2))
