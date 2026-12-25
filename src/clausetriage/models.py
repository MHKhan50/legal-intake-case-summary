"""Sentence scorers per clause category.

* ``describe``   zero-shot: TF-IDF cosine between each sentence and the category name plus its official description.
* ``supervised`` TF-IDF word 1-2 grams and one logistic regression per category.
* ``word_char``  as ``supervised`` with character 3-5 grams added, which catch spelling variants and defined terms
                 ("Licensee's", "sub-license").
* ``context``    word 1-2 grams of the sentence plus the averaged vectors of the sentence before and after it, because
                 CUAD clauses often span several sentence units.

Every scorer has the same interface: ``fit(sentences, labels, groups)`` and ``score(sentences) -> {category: scores}``.
``groups`` gives the contract of each training sentence, so neighbours never cross a contract boundary.
"""

from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np
import scipy.sparse as sp
from joblib import Parallel, delayed
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression


def _lr(C: float) -> LogisticRegression:
    return LogisticRegression(C=C, class_weight="balanced", max_iter=2000, solver="liblinear")


def neighbour_mean(X: sp.csr_matrix, groups: Optional[np.ndarray] = None) -> sp.csr_matrix:
    """Average of the previous and next row, within the same group (contract). Missing neighbours count as zero."""
    n = X.shape[0]
    g = np.zeros(n, int) if groups is None else np.asarray(groups)
    prev_ok = np.r_[False, g[1:] == g[:-1]].astype(float)
    next_ok = np.r_[g[:-1] == g[1:], False].astype(float)
    shift_down = sp.eye(n, k=-1, format="csr")  # row i takes row i-1
    shift_up = sp.eye(n, k=1, format="csr")  # row i takes row i+1
    return (sp.diags(prev_ok) @ shift_down @ X + sp.diags(next_ok) @ shift_up @ X) * 0.5


class Describe:
    name = "describe"

    def __init__(self, descriptions: Dict[str, str]):
        self.desc = descriptions

    def fit(self, sents: List[str], labels: Dict[str, np.ndarray], groups=None):
        self.vec = TfidfVectorizer(sublinear_tf=True, stop_words="english", min_df=2).fit(sents)
        self.q = {c: self.vec.transform([f"{c}. {self.desc.get(c, '')}"]) for c in labels}
        return self

    def score(self, sents: List[str]) -> Dict[str, np.ndarray]:
        X = self.vec.transform(sents)
        return {c: (X @ q.T).toarray().ravel() for c, q in self.q.items()}


class Supervised:
    name = "supervised"

    def __init__(self, C: float = 4.0, char: bool = False, context: bool = False, n_jobs: int = -1):
        self.C, self.char, self.context, self.n_jobs = C, char, context, n_jobs

    def _features(self, sents: List[str], groups=None, fit: bool = False):
        W = self.word.fit_transform(sents) if fit else self.word.transform(sents)
        parts = [W]
        if self.char:
            parts.append(self.chars.fit_transform(sents) if fit else self.chars.transform(sents))
        if self.context:
            parts.append(neighbour_mean(W, groups))
        X = sp.hstack(parts, format="csr") if len(parts) > 1 else W
        X.sum_duplicates()
        X.sort_indices()
        return X

    def fit(self, sents: List[str], labels: Dict[str, np.ndarray], groups=None):
        self.word = TfidfVectorizer(sublinear_tf=True, ngram_range=(1, 2), min_df=2, max_features=200_000)
        if self.char:
            self.chars = TfidfVectorizer(
                sublinear_tf=True, analyzer="char_wb", ngram_range=(3, 5), min_df=3, max_features=200_000
            )
        X = self._features(sents, groups, fit=True)
        cats = [c for c, y in labels.items() if 0 < y.sum() < len(y)]
        fitted = Parallel(n_jobs=self.n_jobs)(delayed(_lr(self.C).fit)(X, labels[c]) for c in cats)
        self.m = dict(zip(cats, fitted))
        return self

    def score(self, sents: List[str]) -> Dict[str, np.ndarray]:
        X = self._features(sents)
        return {c: m.decision_function(X) for c, m in self.m.items()}
