import numpy as np

from clausetriage import data as D
from clausetriage import evaluate as E
from clausetriage.models import Supervised


def test_sentences_keep_offsets():
    t = "This Agreement is governed by Scotland law. The Licensee may not assign it.\n\nSchedule A"
    s = D.sentences(t)
    assert [x["text"] for x in s] == [
        "This Agreement is governed by Scotland law.",
        "The Licensee may not assign it.",
        "Schedule A",
    ]
    assert t[s[1]["start"] : s[1]["end"]].startswith("The Licensee")


def test_long_units_are_cut():
    assert all(x["end"] - x["start"] <= 600 for x in D.sentences("a" * 1500))


def test_metrics_on_a_toy_case():
    contracts = [{"sentences": ["x"] * 5, "labels": {"A": [2]}}, {"sentences": ["x"] * 5, "labels": {"A": []}}]
    scores = [{"A": np.array([0, 0, 5, 1, 0.0])}, {"A": np.array([0, 0, 1, 0, 0.0])}]
    r = E.per_category(scores, contracts, ["A"], 1)["A"]
    assert r["auroc"] == 1 and r["hit@1"] == 1
    assert E.recall_at_budget(scores, contracts, ["A"], 1) == 1
    assert E.reading_budget(scores, contracts, 1) == 2 / 10


def test_supervised_learns_a_keyword():
    sents = [
        "governed by the laws of Delaware",
        "the price is ten dollars",
        "governed by the laws of Texas",
        "delivery within thirty days",
    ] * 5
    y = np.array([1, 0, 1, 0] * 5)
    m = Supervised().fit(sents, {"Governing Law": y})
    s = m.score(["laws of Ohio govern this", "payment in cash"])["Governing Law"]
    assert s[0] > s[1]


def test_paired_boot_sign():
    d, (lo, hi) = E.paired_boot([0, 0, 0, 0], [1, 1, 1, 0])
    assert d == 0.75 and lo <= d <= hi
