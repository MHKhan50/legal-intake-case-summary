"""Two sentence scorers per clause category.
- describe: zero-shot. TF-IDF cosine between each sentence and the category name plus its official description.
- supervised: TF-IDF (word 1-2 grams) + logistic regression per category, trained on the train contracts.
"""

from __future__ import annotations

from typing import Dict, List

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression


class Describe:
    def __init__(self, descriptions: Dict[str, str]):
        self.desc = descriptions

    def fit(self, train_sents: List[str], labels: Dict[str, np.ndarray]):
        self.vec = TfidfVectorizer(sublinear_tf=True, stop_words="english", min_df=2).fit(train_sents)
        self.q = {c: self.vec.transform([f"{c}. {self.desc.get(c, '')}"]) for c in labels}
        return self

    def score(self, sents: List[str]) -> Dict[str, np.ndarray]:
        X = self.vec.transform(sents)
        return {c: (X @ q.T).toarray().ravel() for c, q in self.q.items()}


class Supervised:
    def __init__(self, C: float = 4.0):
        self.C = C

    def fit(self, train_sents: List[str], labels: Dict[str, np.ndarray]):
        self.vec = TfidfVectorizer(sublinear_tf=True, ngram_range=(1, 2), min_df=2, max_features=200_000)
        X = self.vec.fit_transform(train_sents)
        self.m = {}
        for c, y in labels.items():
            if y.sum() == 0:
                continue
            self.m[c] = LogisticRegression(C=self.C, class_weight="balanced", max_iter=2000, solver="liblinear").fit(
                X, y
            )
        return self

    def score(self, sents: List[str]) -> Dict[str, np.ndarray]:
        X = self.vec.transform(sents)
        return {c: m.decision_function(X) for c, m in self.m.items()}
