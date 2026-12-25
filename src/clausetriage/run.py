"""Train on the CUAD train contracts, score the 102 official test contracts, and write results/ and figures/.

Also runs a learning curve (how many annotated contracts a team needs) with the context scorer.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from . import __version__
from . import data as D
from . import evaluate as E
from .models import Describe, Supervised

KS = (1, 3, 5, 10)


def by_k(model_result: dict, k: int) -> dict:
    """Results keyed by k, whether the keys are ints (fresh run) or strings (read back from JSON)."""
    d = model_result["by_k"]
    return d[k] if k in d else d[str(k)]


def labels_matrix(contracts, cats):
    sents, groups, lab = [], [], {c: [] for c in cats}
    for g, ct in enumerate(contracts):
        sents += ct["sentences"]
        groups += [g] * len(ct["sentences"])
        for c in cats:
            y = np.zeros(len(ct["sentences"]), int)
            y[ct["labels"].get(c, [])] = 1
            lab[c].append(y)
    return sents, np.array(groups), {c: np.concatenate(v) for c, v in lab.items()}


def per_contract_recall(scores, contracts, cats, k):
    out = []
    for sc, ct in zip(scores, contracts):
        h = [bool(set(np.argsort(-sc[c])[:k]) & set(ct["labels"][c])) for c in cats if ct["labels"].get(c) and c in sc]
        out.append(np.mean(h) if h else np.nan)
    return np.array(out)


def evaluate_model(model, test, cats) -> tuple[dict, np.ndarray]:
    sc = [model.score(c["sentences"]) for c in test]
    cat3 = E.per_category(sc, test, cats, 3)
    r = {
        "macro_auroc": float(np.nanmean([v["auroc"] for v in cat3.values()])),
        "macro_hit@3": float(np.nanmean([v["hit@3"] for v in cat3.values()])),
        "by_k": {
            k: {"recall": E.recall_at_budget(sc, test, cats, k), "reading": E.reading_budget(sc, test, k)} for k in KS
        },
        "per_category": {c: {kk: vv for kk, vv in v.items() if kk != "hits"} for c, v in cat3.items()},
    }
    return r, per_contract_recall(sc, test, cats, 3)


def learning_curve(train, test, cats, sizes, seeds) -> dict:
    out = {}
    for n in sizes:
        rows = []
        for s in seeds if n < len(train) else [0]:
            idx = np.random.default_rng(s).permutation(len(train))[:n]
            sents, groups, lab = labels_matrix([train[i] for i in idx], cats)
            m = Supervised(context=True).fit(sents, lab, groups)
            r, _ = evaluate_model(m, test, cats)
            rows.append(
                {"recall@3": r["by_k"][3]["recall"], "macro_hit@3": r["macro_hit@3"], "categories_trained": len(m.m)}
            )
            print(f"  learning curve n={n} seed={s}: recall@3 {rows[-1]['recall@3']:.3f}", flush=True)
        out[str(n)] = {
            "runs": rows,
            "mean_recall@3": float(np.mean([r["recall@3"] for r in rows])),
            "min_recall@3": float(np.min([r["recall@3"] for r in rows])),
            "max_recall@3": float(np.max([r["recall@3"] for r in rows])),
        }
    return out


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(prog="clausetriage", description=__doc__)
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="results")
    ap.add_argument("--figures", default="figures")
    ap.add_argument("--curve-sizes", default="25,50,100,200,408")
    ap.add_argument("--curve-seeds", type=int, default=3)
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)

    ds = D.load(a.data)
    cats = ds["categories"]
    train = [c for c in ds["contracts"] if c["split"] == "train"]
    test = [c for c in ds["contracts"] if c["split"] == "test"]
    sents, groups, lab = labels_matrix(train, cats)
    import time

    t0 = time.time()
    print(
        f"train {len(train)} contracts / {len(sents)} sentences; test {len(test)}; {len(cats)} categories", flush=True
    )

    describe = Describe(D.descriptions(a.data)).fit(sents, lab)
    context = Supervised(context=True).fit(sents, lab, groups)
    models = {
        "describe": describe,
        "supervised": Supervised().fit(sents, lab, groups),
        "word_char": Supervised(char=True).fit(sents, lab, groups),
        "context": context,
    }
    print(f"fitted all scorers in {time.time() - t0:.0f}s", flush=True)
    res = {
        "version": __version__,
        "n_train": len(train),
        "n_test": len(test),
        "n_categories": len(cats),
        "test_sentences": int(sum(len(c["sentences"]) for c in test)),
        "models": {},
        "paired_recall@3": {},
    }
    pc = {}
    for name, m in models.items():
        res["models"][name], pc[name] = evaluate_model(m, test, cats)
        print(
            name,
            json.dumps({k: round(res["models"][name][k], 4) for k in ("macro_auroc", "macro_hit@3")}),
            f"recall@3 {res['models'][name]['by_k'][3]['recall']:.4f}",
            flush=True,
        )
    for name in models:
        if name == "supervised":
            continue
        ok = ~np.isnan(pc["supervised"]) & ~np.isnan(pc[name])
        res["paired_recall@3"][f"{name}_minus_supervised"] = E.paired_boot(pc["supervised"][ok], pc[name][ok])

    sizes = [int(x) for x in a.curve_sizes.split(",") if int(x) <= len(train)]
    res["learning_curve"] = learning_curve(train, test, cats, sizes, list(range(a.curve_seeds)))

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(res, indent=1))
    (out / "summary.md").write_text(markdown(res))
    from .report import figures

    figures(res, Path(a.figures))
    print((out / "summary.md").read_text())
    return res


def markdown(r: dict) -> str:
    head = " | ".join(f"k={k}: recall / read" for k in KS)
    L = [f"| Scorer | Presence AUROC (macro) | Hit@3 (macro) | {head} |", "|---" * (3 + len(KS)) + "|"]
    for n, m in r["models"].items():
        cells = " | ".join(f"{v['recall']:.3f} / {v['reading'] * 100:.1f}%" for v in m["by_k"].values())
        L.append(f"| {n} | {m['macro_auroc']:.3f} | {m['macro_hit@3']:.3f} | {cells} |")
    L += ["", "Paired difference in per-contract recall at k=3 (bootstrap over test contracts):", ""]
    for k, (d, (lo, hi)) in r["paired_recall@3"].items():
        L.append(f"- {k}: {d:+.3f} [{lo:+.3f}, {hi:+.3f}]")
    L += ["", "| Training contracts | recall@3 (mean) | min | max |", "|---|---|---|---|"]
    for n, v in r["learning_curve"].items():
        L.append(f"| {n} | {v['mean_recall@3']:.3f} | {v['min_recall@3']:.3f} | {v['max_recall@3']:.3f} |")
    best = max(r["models"], key=lambda n: by_k(r["models"][n], 3)["recall"])
    L += [
        "",
        f"| Category | contracts with clause | Hit@3 describe | Hit@3 supervised | Hit@3 {best} |",
        "|---|---|---|---|---|",
    ]
    ds, sp_, bs = (r["models"][x]["per_category"] for x in ("describe", "supervised", best))
    for c in sorted(sp_, key=lambda c: -sp_[c]["n_with"]):
        L.append(f"| {c} | {sp_[c]['n_with']} | {ds[c]['hit@3']:.3f} | {sp_[c]['hit@3']:.3f} | {bs[c]['hit@3']:.3f} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
