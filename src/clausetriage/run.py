"""Train on the 408 train contracts, score the 102 official test contracts, write results/."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from . import data as D
from . import evaluate as E
from .models import Describe, Supervised


def labels_matrix(contracts, cats):
    sents, lab = [], {c: [] for c in cats}
    for ct in contracts:
        sents += ct["sentences"]
        for c in cats:
            y = np.zeros(len(ct["sentences"]), int)
            y[ct["labels"].get(c, [])] = 1
            lab[c].append(y)
    return sents, {c: np.concatenate(v) for c, v in lab.items()}


def per_contract_recall(scores, contracts, cats, k):
    out = []
    for sc, ct in zip(scores, contracts):
        h = [bool(set(np.argsort(-sc[c])[:k]) & set(ct["labels"][c])) for c in cats if ct["labels"].get(c) and c in sc]
        out.append(np.mean(h) if h else np.nan)
    return np.array(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="results")
    a = ap.parse_args(argv)
    ds = D.load(a.data)
    cats = ds["categories"]
    train = [c for c in ds["contracts"] if c["split"] == "train"]
    test = [c for c in ds["contracts"] if c["split"] == "test"]
    sents, lab = labels_matrix(train, cats)
    print(
        f"train {len(train)} contracts / {len(sents)} sentences; test {len(test)}; {len(cats)} categories", flush=True
    )
    models = {"describe": Describe(D.descriptions(a.data)).fit(sents, lab), "supervised": Supervised().fit(sents, lab)}
    res = {
        "n_train": len(train),
        "n_test": len(test),
        "n_categories": len(cats),
        "test_sentences": int(sum(len(c["sentences"]) for c in test)),
        "models": {},
    }
    pc = {}
    for name, m in models.items():
        sc = [m.score(c["sentences"]) for c in test]
        cat3 = E.per_category(sc, test, cats, 3)
        r = {
            "macro_auroc": float(np.nanmean([v["auroc"] for v in cat3.values()])),
            "macro_hit@3": float(np.nanmean([v["hit@3"] for v in cat3.values()])),
            "by_k": {
                k: {"recall": E.recall_at_budget(sc, test, cats, k), "reading": E.reading_budget(sc, test, k)}
                for k in (1, 3, 5, 10)
            },
            "per_category": {c: {kk: vv for kk, vv in v.items() if kk != "hits"} for c, v in cat3.items()},
        }
        res["models"][name] = r
        pc[name] = per_contract_recall(sc, test, cats, 3)
        print(name, json.dumps({k: r[k] for k in ("macro_auroc", "macro_hit@3")}), flush=True)
    ok = ~np.isnan(pc["describe"]) & ~np.isnan(pc["supervised"])
    res["supervised_minus_describe_recall@3"] = E.paired_boot(pc["describe"][ok], pc["supervised"][ok])
    Path(a.out).mkdir(exist_ok=True)
    Path(a.out, "summary.json").write_text(json.dumps(res, indent=1))
    Path(a.out, "summary.md").write_text(markdown(res))
    print(Path(a.out, "summary.md").read_text())


def markdown(r):
    L = [
        "| Scorer | Presence AUROC (macro) | Hit@3 (macro) | "
        + " | ".join(f"k={k}: recall / read" for k in (1, 3, 5, 10))
        + " |",
        "|---|---|---|---|---|---|---|",
    ]
    for n, m in r["models"].items():
        L.append(
            f"| {n} | {m['macro_auroc']:.3f} | {m['macro_hit@3']:.3f} | "
            + " | ".join(f"{v['recall']:.3f} / {v['reading'] * 100:.1f}%" for v in m["by_k"].values())
            + " |"
        )
    d, (lo, hi) = r["supervised_minus_describe_recall@3"]
    L += [
        "",
        f"Supervised minus describe, recall at k=3 (bootstrap over test contracts): {d:+.3f} [{lo:+.3f}, {hi:+.3f}]",
        "",
        "| Category | contracts with clause | AUROC describe | AUROC supervised | Hit@3 describe | Hit@3 supervised |",
        "|---|---|---|---|---|---|",
    ]
    ds, sp = r["models"]["describe"]["per_category"], r["models"]["supervised"]["per_category"]
    for c in sorted(sp, key=lambda c: -sp[c]["n_with"]):
        L.append(
            f"| {c} | {sp[c]['n_with']} | {ds[c]['auroc']:.3f} | {sp[c]['auroc']:.3f} | "
            f"{ds[c]['hit@3']:.3f} | {sp[c]['hit@3']:.3f} |"
        )
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
