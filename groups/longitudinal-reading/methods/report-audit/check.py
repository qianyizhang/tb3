"""No model or clinical data needed for the synthetic regression. Optionally check a private build."""

import argparse
import copy
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

import audit


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def reject(fn, *args):
    try:
        fn(*args)
    except (ValueError, FileExistsError):
        return
    raise AssertionError(f"expected rejection in {fn.__name__}")


def key_answers(items, form):
    answers = {}
    for k, item in items.items():
        review = item["variants"][form]
        answers[k] = {
            "verdict": review["verdict"],
            "evidence": review["evidence"][0],
            "number": item["number"],
        }
    return answers


def check(root):
    items = audit.load_bundle(root)
    with TemporaryDirectory() as d:
        left, right = [Path(d) / f"{form}.json" for form in audit.FORMS]
        for form, path in zip(audit.FORMS, (left, right), strict=True):
            packet = audit.read(root / form / "items.json")
            require(set(packet) == set(items), "item IDs")
            answers = key_answers(items, form)
            audit.write(path, answers)
            for name, doc in packet.items():
                require(set(doc) == {"claim", "passages"}, "review details exposed")
                require(
                    all(set(p) == {"report", "section", "text"} for p in doc["passages"].values()),
                    "source details exposed",
                )
                require(doc["claim"] == items[name]["variants"][form]["claim"], "wrong claim")
                require(
                    doc["passages"] == audit.read(root / "A/items.json")[name]["passages"],
                    "paired input mismatch",
                )
                for ids in items[name]["variants"][form]["evidence"]:
                    alt = copy.deepcopy(answers)
                    alt[name]["evidence"] = list(reversed(ids))
                    require(audit.grade(items, form, alt)[name]["exact"], "alternate evidence")
                for field, fault in [
                    ("evidence", list(doc["passages"])),
                    ("number", 999.0),
                    ("verdict", items[name]["variants"]["B" if form == "A" else "A"]["verdict"]),
                ]:
                    bad = copy.deepcopy(answers)
                    bad[name][field] = fault
                    require(not audit.grade(items, form, bad)[name]["exact"], f"{name} {field}")
        require(
            audit.evaluate(root, "A", left, right)["all_supplied_forms_exact"] == len(items),
            "key round trip",
        )
        require(
            audit.evaluate(root, "A", left, left)["all_supplied_forms_exact"] == 0,
            "claim-insensitive copy",
        )
        reject(audit.grade, items, "A", {})
        name = next(iter(answers))
        for bad in [
            {"evidence": ["P1", "P1"]},
            {"evidence": ["bogus"]},
            {"number": True},
            {"number": float("nan")},
            {"extra": 0},
        ]:
            malformed = copy.deepcopy(answers)
            malformed[name].update(bad)
            reject(audit.grade, items, "B", malformed)
        left.write_text('{"x":1,"x":2}')
        reject(audit.read, left)
    print(
        f"Verified {len(items)} pairs, reference round trip, altered verdicts, numbers, citations, duplicate and malformed inputs."
    )


def synthetic():
    with TemporaryDirectory() as d:
        folder = Path(d)
        src, spec, root = [folder / f for f in ("source.csv", "spec.json", "bundle")]
        with src.open("w", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["VolumeName", "Findings_EN", "Impressions_EN"])
            for i in [1, 2]:
                writer.writerow([f"train_42_a_{i}.nii.gz", "A\nB", "C"])
        p = {
            "scan": "train_42_a",
            "field": "Findings_EN",
            "start": 0,
            "stop": 1,
            "sha256": audit.digest("A"),
        }
        q = {**p, "start": 2, "stop": 3, "sha256": audit.digest("B")}
        a = {"claim": "A", "verdict": "supported", "why": "example", "evidence": [["P1"]]}
        item = {
            "passages": [p, q],
            "limit": "synthetic",
            "calculation": "percent",
            "operands": [50, 38],
            "variants": {"A": a, "B": {**a, "claim": "B", "verdict": "refuted"}},
        }
        manifest = {"source_sha256": audit.digest(src.read_text()), "items": {"Q": item}}
        audit.write(spec, manifest)
        audit.prepare(src, spec, root)
        require(audit.load_bundle(root)["Q"]["number"] == -24, "denominator or sign")
        check(root)
        reject(audit.prepare, src, spec, root)
        for field in ("A/items.json", "host/key.json"):
            path = root / field
            saved = path.read_bytes()
            path.write_bytes(saved + b" ")
            reject(audit.load_bundle, root)
            path.write_bytes(saved)
        for change in ({"complete": True}, {"sha256": "wrong"}, {"scan": "train_42_b"}):
            item["passages"][0] = {**p, **change}
            audit.write(spec, manifest)
            reject(audit.prepare, src, spec, folder / "bad")
        item["passages"][0] = p
        src.write_text(src.read_text().replace('B",C', 'B",D', 1))
        audit.write(spec, manifest)
        reject(audit.prepare, src, spec, folder / "bad")
        manifest["source_sha256"] = audit.digest(src.read_text())
        audit.write(spec, manifest)
        reject(audit.prepare, src, spec, folder / "bad")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, nargs="?")
    args = parser.parse_args()
    synthetic()
    if args.bundle:
        check(args.bundle)
