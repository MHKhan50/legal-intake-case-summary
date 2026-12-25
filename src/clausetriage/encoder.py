"""Dense sentence-encoder scorer, run on a GPU (Kaggle notebook ``notebooks/clausetriage_encoder_gpu.ipynb``).

Each sentence is embedded once with a pretrained sentence encoder, then one logistic regression per category is fitted
on the embedding of the sentence and the mean embedding of its neighbours (same context idea as the sparse
``context`` scorer). Scores go through the same metrics as every other scorer, so results are directly comparable.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

import numpy as np
from sklearn.linear_model import LogisticRegression

from . import data as D
from . import evaluate as Ev
from .models import Supervised
from .run import evaluate_model, labels_matrix


def neighbour_mean_dense(X: np.ndarray, groups: np.ndarray) -> np.ndarray:
    prev = np.vstack([np.zeros((1, X.shape[1])), X[:-1]]) * np.r_[False, groups[1:] == groups[:-1]][:, None]
    nxt = np.vstack([X[1:], np.zeros((1, X.shape[1]))]) * np.r_[groups[:-1] == groups[1:], False][:, None]
    return 0.5 * (prev + nxt)


class DenseScorer:
    name = "encoder"

    def __init__(self, embed, C: float = 1.0):
        self.embed, self.C = embed, C

    def fit(self, sents: List[str], labels: Dict[str, np.ndarray], groups: np.ndarray):
        E = self.embed(sents)
        X = np.hstack([E, neighbour_mean_dense(E, groups)])
        self.m = {
            c: LogisticRegression(C=self.C, class_weight="balanced", max_iter=3000).fit(X, y)
            for c, y in labels.items()
            if 0 < y.sum() < len(y)
        }
        return self

    def score(self, sents: List[str]) -> Dict[str, np.ndarray]:
        E = self.embed(sents)
        X = np.hstack([E, neighbour_mean_dense(E, np.zeros(len(sents), int))])
        return {c: m.decision_function(X) for c, m in self.m.items()}


def cached_embedder(model_name: str, batch_size: int = 256):
    """Wraps a sentence-transformers model with a cache, so each unique sentence is embedded once."""
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(model_name)
    cache: Dict[str, np.ndarray] = {}

    def embed(sents: List[str]) -> np.ndarray:
        new = list(dict.fromkeys(s for s in sents if s not in cache))
        if new:
            vecs = model.encode(new, batch_size=batch_size, normalize_embeddings=True, show_progress_bar=False)
            cache.update(zip(new, vecs))
        return np.stack([cache[s] for s in sents])

    return embed


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="results/encoder")
    ap.add_argument("--models", default="BAAI/bge-base-en-v1.5,nlpaueb/legal-bert-base-uncased")
    a = ap.parse_args(argv)
    ds = D.load(a.data)
    cats = ds["categories"]
    train = [c for c in ds["contracts"] if c["split"] == "train"]
    test = [c for c in ds["contracts"] if c["split"] == "test"]
    sents, groups, lab = labels_matrix(train, cats)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    base, base_pc = evaluate_model(Supervised(context=True).fit(sents, lab, groups), test, cats)
    res = {"context_baseline": {"macro_hit@3": base["macro_hit@3"], "recall@3": base["by_k"][3]["recall"]}}
    for name in a.models.split(","):
        m = DenseScorer(cached_embedder(name)).fit(sents, lab, groups)
        r, pc = evaluate_model(m, test, cats)
        res[name] = r
        ok = ~np.isnan(pc) & ~np.isnan(base_pc)
        r["minus_context_recall@3"] = Ev.paired_boot(base_pc[ok], pc[ok])
        print(name, r["macro_hit@3"], r["by_k"][3], flush=True)
        (out / "encoder_summary.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    main()
