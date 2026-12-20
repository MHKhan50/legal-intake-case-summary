"""Metrics on the test contracts.
- Presence AUROC: does the contract contain the clause? Contract score = its highest sentence score.
- Hit@k: among contracts that contain the clause, share where a lawyer-annotated sentence is in the top k.
- Reading budget: share of all sentences a reviewer reads when shown the top k per category (union).
"""

from __future__ import annotations

from typing import Dict, List

import numpy as np
from sklearn.metrics import roc_auc_score


def per_category(scores: List[Dict[str, np.ndarray]], contracts: List[Dict], cats: List[str], k: int):
    rows = {}
    for c in cats:
        pres, top, hits = [], [], []
        for sc, ct in zip(scores, contracts):
            s = sc.get(c)
            if s is None:
                continue
            gold = set(ct["labels"].get(c, []))
            pres.append(float(bool(gold)))
            top.append(float(s.max()))
            if gold:
                hits.append(float(bool(set(np.argsort(-s)[:k]) & gold)))
        auc = roc_auc_score(pres, top) if 0 < sum(pres) < len(pres) else float("nan")
        rows[c] = {
            "n_with": int(sum(pres)),
            "auroc": auc,
            f"hit@{k}": float(np.mean(hits)) if hits else float("nan"),
            "hits": hits,
        }
    return rows


def reading_budget(scores, contracts, k: int) -> float:
    read = tot = 0
    for sc, ct in zip(scores, contracts):
        idx = set()
        for s in sc.values():
            idx |= set(np.argsort(-s)[:k].tolist())
        read += len(idx)
        tot += len(ct["sentences"])
    return read / tot


def recall_at_budget(scores, contracts, cats, k: int) -> float:
    """Share of (contract, category) clauses present for which the top k contain an annotated sentence."""
    h = []
    for sc, ct in zip(scores, contracts):
        for c in cats:
            gold = set(ct["labels"].get(c, []))
            if gold and c in sc:
                h.append(bool(set(np.argsort(-sc[c])[:k]) & gold))
    return float(np.mean(h))


def paired_boot(a: List[float], b: List[float], n: int = 2000, seed: int = 0):
    a, b = np.asarray(a, float), np.asarray(b, float)
    r = np.random.default_rng(seed)
    idx = r.integers(0, len(a), (n, len(a)))
    d = (b[idx] - a[idx]).mean(1)
    return float((b - a).mean()), [float(np.quantile(d, 0.025)), float(np.quantile(d, 0.975))]
