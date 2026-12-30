"""For the lawyer: a reading list for one contract.

    python -m clausetriage.review train --out clause-model.joblib          # once: fits on all 510 CUAD contracts
    python -m clausetriage.review contract.txt --model clause-model.joblib [--k 3] [--out reading-list.md]

The model is the study's best scorer (word TF-IDF + neighbouring sentences, logistic regression per clause type).
For each clause type it marks the top-k sentences; a type is listed as "found" when its best sentence scores above
zero (the classifier's 50% point) and as "check" otherwise, so absence is never asserted. The list says how much
of the contract it asks the lawyer to read. It is a triage aid, not legal advice: every clause it marks must be
read in full, and a missing clause type must be confirmed by reading.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List

import numpy as np

from .data import sentences
from .models import Supervised


def train(out: str, root: str = "data") -> None:
    import joblib

    from .data import load

    d = load(root)
    sents, groups, labels = [], [], {c: [] for c in d["categories"]}
    for g, c in enumerate(d["contracts"]):
        n = len(c["sentences"])
        sents += c["sentences"]
        groups += [g] * n
        for cat in labels:
            y = np.zeros(n, dtype=int)
            y[c["labels"].get(cat, [])] = 1
            labels[cat].append(y)
    m = Supervised(context=True).fit(sents, {k: np.concatenate(v) for k, v in labels.items()}, np.array(groups))
    joblib.dump(m, out)
    print(f"trained on {len(d['contracts'])} contracts, {len(m.m)} clause types -> {out}")


def reading_list(text: str, model, k: int = 3) -> Dict:
    units = sentences(text)
    sc = model.score([u["text"] for u in units])
    found, check, marked = [], [], set()
    for cat, s in sorted(sc.items()):
        top = [int(i) for i in np.argsort(-s)[:k]]
        if s[top[0]] > 0:
            hits = [i for i in top if s[i] > 0] or top[:1]
            found.append({"type": cat, "score": float(s[top[0]]), "sentences": hits})
            marked.update(hits)
        else:
            check.append(cat)
    chars = sum(units[i]["end"] - units[i]["start"] for i in marked)
    return {
        "units": units,
        "found": sorted(found, key=lambda f: -f["score"]),
        "check": check,
        "share_to_read": chars / max(1, len(text)),
    }


def markdown(r: Dict, title: str = "Contract") -> str:
    u = r["units"]
    out = [
        f"# Reading list: {title}",
        "",
        f"Read the {len(r['found'])} clause types below (about {r['share_to_read']:.0%} of the text).",
        "",
    ]
    for f in r["found"]:
        out.append(f"## {f['type']}")
        for i in f["sentences"]:
            out.append(f"- chars {u[i]['start']}-{u[i]['end']}: {u[i]['text'][:300]}")
        out.append("")
    if r["check"]:
        out += ["## Not found by the model: confirm by reading", "", ", ".join(r["check"]), ""]
    out.append("Triage aid only, not legal advice. Read every marked clause in full.")
    return "\n".join(out) + "\n"


def main(argv: List[str] = None):
    ap = argparse.ArgumentParser(prog="clausetriage.review")
    ap.add_argument("contract", help="a .txt contract, or 'train'")
    ap.add_argument("--model", default="clause-model.joblib")
    ap.add_argument("--out")
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--data", default="data")
    ap.add_argument(
        "--playbook",
        nargs="?",
        const="",
        default=None,
        help="also check the team's positions (JSON; without a file: the built-in example playbook)",
    )
    a = ap.parse_args(argv)
    if a.contract == "train":
        return train(a.out or a.model, a.data)
    import joblib

    text = Path(a.contract).read_text(encoding="utf-8", errors="replace")
    r = reading_list(text, joblib.load(a.model), a.k)
    md = markdown(r, Path(a.contract).name)
    if a.playbook is not None:
        from . import playbook as pb

        md += "\n" + pb.markdown(
            pb.review(r["found"], r["check"], r["units"], pb.load(a.playbook or None)), Path(a.contract).name
        )
    if a.out:
        Path(a.out).write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
