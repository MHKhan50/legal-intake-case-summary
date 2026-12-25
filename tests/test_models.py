import numpy as np
import scipy.sparse as sp

from clausetriage.encoder import neighbour_mean_dense
from clausetriage.models import Describe, Supervised, neighbour_mean

SENTS = [
    "This Agreement shall be governed by the laws of Delaware.",
    "The price is ten dollars per unit.",
    "This Agreement shall be governed by the laws of Texas.",
    "Delivery shall occur within thirty days.",
] * 6
Y = {"Governing Law": np.array([1, 0, 1, 0] * 6), "Price": np.array([0, 1, 0, 0] * 6)}
GROUPS = np.repeat(np.arange(6), 4)


def test_neighbour_mean_stays_inside_each_contract():
    X = sp.csr_matrix(np.arange(1, 7, dtype=float).reshape(-1, 1))
    g = np.array([0, 0, 0, 1, 1, 1])
    got = neighbour_mean(X, g).toarray().ravel()
    # Row 2 (last of contract 0) sees only row 1; row 3 (first of contract 1) sees only row 4.
    assert np.allclose(got, [1.0, 2.0, 1.0, 2.5, 5.0, 2.5])
    assert np.allclose(neighbour_mean_dense(X.toarray(), g).ravel(), got)


def test_every_supervised_variant_ranks_the_right_sentence_first():
    test = ["Ohio law governs this Agreement.", "Payment is due in cash."]
    for m in (Supervised(), Supervised(char=True), Supervised(context=True)):
        s = m.fit(SENTS, Y, GROUPS).score(test)
        assert s["Governing Law"][0] > s["Governing Law"][1]


def test_categories_without_positives_are_skipped():
    m = Supervised().fit(SENTS, {**Y, "Empty": np.zeros(len(SENTS), int)}, GROUPS)
    assert "Empty" not in m.score(["x y z"])


def test_describe_ranks_by_description():
    d = Describe({"Governing Law": "Laws that govern the agreement; governed by.", "Price": "The price paid."}).fit(
        SENTS, Y
    )
    s = d.score(["governed by the laws of Ohio", "delivery dates"])
    assert s["Governing Law"][0] > s["Governing Law"][1]
