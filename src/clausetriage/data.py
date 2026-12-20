"""CUAD v1 (Hendrycks et al., 2021; CC BY 4.0): 510 commercial contracts, 41 clause categories, lawyer-annotated spans.
Downloaded from the authors' GitHub repository into data/ on first use; never committed."""

from __future__ import annotations

import json
import re
import subprocess
import zipfile
from pathlib import Path
from typing import Dict, List

REPO = "https://github.com/TheAtticusProject/cuad.git"
COMMIT_NOTE = "data.zip from TheAtticusProject/cuad (main branch)"
# Metadata fields, not clauses to review: left out of the triage task.
SKIP = {"Document Name", "Parties", "Agreement Date", "Effective Date"}


def fetch(root: str = "data") -> Path:
    root_p = Path(root)
    out = root_p / "CUADv1.json"
    if out.exists():
        return root_p
    root_p.mkdir(parents=True, exist_ok=True)
    src = root_p / "cuad_repo"
    if not src.exists():
        subprocess.run(["git", "clone", "-q", "--depth", "1", REPO, str(src)], check=True)
    with zipfile.ZipFile(src / "data.zip") as z:
        z.extract("CUADv1.json", root_p)
        z.extract("test.json", root_p)
    return root_p


_SPLIT = re.compile(r"(?<=[.;:])\s+(?=[A-Z(\"])|\n\s*\n")


def sentences(text: str) -> List[Dict]:
    """Split into sentence-like units with character offsets. Very long units are cut at 600 characters."""
    out, pos = [], 0
    for m in list(_SPLIT.finditer(text)) + [None]:
        end = m.start() if m else len(text)
        s, e = pos, end
        while e - s > 600:
            out.append((s, s + 600))
            s += 600
        if text[s:e].strip():
            out.append((s, e))
        pos = m.end() if m else len(text)
    return [{"start": s, "end": e, "text": " ".join(text[s:e].split())} for s, e in out if len(text[s:e].strip()) > 2]


def category(qid: str) -> str:
    return qid.split("__", 1)[1]


def load(root: str = "data") -> Dict:
    """Contracts as sentence lists with per-category sentence labels; official CUAD test split (102 contracts)."""
    root_p = fetch(root)
    test_titles = {d["title"] for d in json.load(open(root_p / "test.json"))["data"]}
    contracts, cats = [], set()
    for d in json.load(open(root_p / "CUADv1.json"))["data"]:
        p = d["paragraphs"][0]
        sents = sentences(p["context"])
        labels: Dict[str, List[int]] = {}
        for q in p["qas"]:
            c = category(q["id"])
            if c in SKIP:
                continue
            cats.add(c)
            hit = set()
            for a in q["answers"]:
                s0, s1 = a["answer_start"], a["answer_start"] + len(a["text"])
                hit |= {i for i, s in enumerate(sents) if s["start"] < s1 and s["end"] > s0}
            labels[c] = sorted(hit)
        contracts.append(
            {
                "title": d["title"],
                "split": "test" if d["title"] in test_titles else "train",
                "sentences": [s["text"] for s in sents],
                "labels": labels,
            }
        )
    return {"contracts": contracts, "categories": sorted(cats)}


def descriptions(root: str = "data") -> Dict[str, str]:
    import csv

    path = Path(root) / "cuad_repo" / "category_descriptions.csv"
    out = {}
    with open(path, encoding="utf-8-sig") as f:
        for row in csv.reader(f):
            if row and row[0].startswith("Category:"):
                out[row[0].split(":", 1)[1].strip()] = row[1].split(":", 1)[1].strip()
    return out
