"""Prepare isolated text packets and compare structured answers with a private review key."""

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

HERE = Path(__file__).resolve().parent
FORMS = ("A", "B")
Verdict = Literal["supported", "refuted", "unresolved"]


class Record(BaseModel):
    model_config = ConfigDict(
        strict=True, extra="forbid", allow_inf_nan=False, hide_input_in_errors=True
    )


class Answer(Record):
    verdict: Verdict
    evidence: list[str] = Field(min_length=1)
    number: float | None


class Passage(Record):
    scan: str
    field: Literal["Findings_EN", "Impressions_EN"]
    start: int = Field(ge=0)
    stop: int = Field(gt=0)
    sha256: str
    complete: bool = False


class Review(Record):
    claim: str = Field(min_length=1)
    verdict: Verdict
    evidence: list[list[str]] = Field(min_length=1)
    why: str = Field(min_length=1)


class Item(Record):
    passages: list[Passage] = Field(min_length=2)
    variants: dict[str, Review]
    calculation: Literal["percent", "difference"] | None = None
    operands: list[int] = Field(default_factory=list)
    limit: str


class Spec(Record):
    source_sha256: str
    items: dict[str, Item] = Field(min_length=1)


def unique(fields):
    result = dict(fields)
    if len(result) != len(fields):
        raise ValueError("Duplicate JSON property")
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def calculate(item):
    if not item.calculation:
        if item.operands:
            raise ValueError("Unexpected operands")
        return None
    before, after = item.operands
    if item.calculation == "percent":
        if before <= 0:
            raise ValueError("Invalid baseline")
        return round(100 * (after - before) / before, 1)
    return after - before


def prepare(source, spec_path, destination):
    spec = Spec.model_validate(read(spec_path))
    if hashlib.sha256(source.read_bytes()).hexdigest() != spec.source_sha256:
        raise ValueError("Wrong source CSV")
    needed = {p.scan for item in spec.items.values() for p in item.passages}
    records = {}
    with source.open(encoding="utf-8-sig", newline="") as f:
        for i, row in enumerate(csv.DictReader(f), 1):
            scan = row.pop("VolumeName").rsplit("_", 1)[0]
            if scan in needed:
                indices, first = records.setdefault(scan, ([], row))
                if first != row:
                    raise ValueError("Reconstruction text mismatch")
                indices.append(i)
    if set(records) != needed:
        raise ValueError("Selected scan missing")
    keys = {}
    packets = {form: {} for form in FORMS}
    patients = set()
    for name, item in spec.items.items():
        subjects = {p.scan.rsplit("_", 1)[0] for p in item.passages}
        if len(subjects) != 1 or patients & subjects or set(item.variants) != set(FORMS):
            raise ValueError("Expected one distinct patient and both forms per item")
        patients.update(subjects)
        scans = list(dict.fromkeys(p.scan for p in item.passages))
        passages = {}
        for j, p in enumerate(item.passages, 1):
            field = records[p.scan][1][p.field]
            text = field[p.start : p.stop]
            if not text.strip() or p.stop > len(field) or digest(text) != p.sha256:
                raise ValueError(f"{name} source passage mismatch")
            if p.complete and text != field:
                raise ValueError("Partial section marked complete")
            label = "Findings" if p.field == "Findings_EN" else "Impression"
            section = label + (" (complete)" if p.complete else " (excerpt)")
            passages[f"P{j}"] = {
                "report": chr(65 + scans.index(p.scan)),
                "section": section,
                "text": text,
            }
        number = calculate(item)
        if item.variants["A"].verdict == item.variants["B"].verdict:
            raise ValueError("Paired controls require a verdict change")
        keys[name] = {
            "number": number,
            "records": {s: records[s][0] for s in scans},
            **item.model_dump(),
        }
        for form, review in item.variants.items():
            for group in review.evidence:
                if not group or len(set(group)) != len(group) or not set(group) <= set(passages):
                    raise ValueError(f"{name} invalid evidence key")
            packets[form][name] = {"claim": review.claim, "passages": passages}
    destination.mkdir(mode=0o700, parents=True, exist_ok=False)
    prompt = (HERE / "instruction.md").read_text(encoding="utf-8")
    hashes = {}
    for form, packet in packets.items():
        target = destination / form
        target.mkdir()
        (target / "instruction.md").write_text(prompt, encoding="utf-8")
        write(target / "items.json", packet)
        hashes[form] = digest((target / "items.json").read_text(encoding="utf-8"))
    host = destination / "host"
    host.mkdir()
    write(
        host / "key.json",
        {
            "source_sha256": spec.source_sha256,
            "items": keys,
            "packets": hashes,
            "prompt": digest(prompt),
            "spec": digest(spec_path.read_text(encoding="utf-8")),
        },
    )
    key_hash = hashlib.sha256((host / "key.json").read_bytes()).hexdigest()
    (host / "key.sha256").write_text(key_hash + "\n", encoding="utf-8")
    return {"items": len(keys), "forms": hashes, "reference": key_hash}


def load_bundle(root):
    path = root / "host/key.json"
    if (
        hashlib.sha256(path.read_bytes()).hexdigest()
        != (root / "host/key.sha256").read_text().strip()
    ):
        raise ValueError("Review key drift")
    key = read(path)
    for form in FORMS:
        folder = root / form
        if {f.name for f in folder.iterdir()} != {"instruction.md", "items.json"}:
            raise ValueError("Unexpected packet contents")
        for name, sha in [("instruction.md", key["prompt"]), ("items.json", key["packets"][form])]:
            path = folder / name
            if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != sha:
                raise ValueError("Packet drift")
    return key["items"]


def grade(items, form, raw):
    if not isinstance(raw, dict) or set(raw) != set(items):
        raise ValueError("Expected all item IDs exactly once")
    scores = {}
    for name, item in items.items():
        answer = Answer.model_validate(raw[name])
        gold = item["variants"][form]
        cited = set(answer.evidence)
        valid = {f"P{n + 1}" for n in range(len(item["passages"]))}
        if len(cited) != len(answer.evidence) or not cited <= valid:
            raise ValueError(f"{name} duplicate or unknown evidence")
        verdict = answer.verdict == gold["verdict"]
        evidence = any(set(group) == cited for group in gold["evidence"])
        number = answer.number == item["number"]
        scores[name] = {
            "verdict": verdict,
            "evidence": evidence,
            "number": number if item["number"] is not None else None,
            "exact": verdict and evidence and number,
        }
    return scores


def evaluate(root, form, path, second=None):
    items = load_bundle(root)
    forms = {form: grade(items, form, read(path))}
    if second:
        other = "B" if form == "A" else "A"
        forms[other] = grade(items, other, read(second))
    return {
        "total": len(items),
        "all_supplied_forms_exact": sum(
            all(scores[k]["exact"] for scores in forms.values()) for k in items
        ),
        "by_form": {
            f: {
                **{
                    metric: sum(x[metric] is True for x in ss.values())
                    for metric in ("verdict", "evidence", "number", "exact")
                },
                "numeric_total": sum(x["number"] is not None for x in ss.values()),
                "items": ss,
            }
            for f, ss in forms.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    build = cmds.add_parser("build")
    for name in ("source", "spec", "destination"):
        build.add_argument(name, type=Path)
    score = cmds.add_parser("grade")
    score.add_argument("bundle", type=Path)
    score.add_argument("form", choices=FORMS)
    score.add_argument("answer", type=Path)
    score.add_argument("--other-answer", type=Path)
    args = parser.parse_args()
    try:
        result = (
            prepare(args.source, args.spec, args.destination)
            if args.command == "build"
            else evaluate(args.bundle, args.form, args.answer, args.other_answer)
        )
    except (OSError, ValueError, ValidationError) as error:
        sys.exit(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
