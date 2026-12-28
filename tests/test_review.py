import numpy as np

from clausetriage.models import Supervised
from clausetriage.review import markdown, reading_list

TRAIN = [
    "The liability of either party shall not exceed the fees paid in the prior twelve months.",
    "In no event shall total liability exceed the amount paid under this agreement.",
    "Employee shall not compete with the company for two years after termination.",
    "The contractor agrees not to compete in the territory during the term.",
    "This agreement is governed by the laws of England.",
    "Payment is due within thirty days of invoice.",
    "The parties will meet quarterly to review progress.",
    "Notices must be sent in writing to the addresses above.",
] * 3


def model():
    y_cap = np.array([1, 1, 0, 0, 0, 0, 0, 0] * 3)
    y_nc = np.array([0, 0, 1, 1, 0, 0, 0, 0] * 3)
    y_rare = np.array([0, 0, 0, 0, 0, 0, 0, 1] * 3)
    return Supervised(C=10, context=False, n_jobs=1).fit(
        TRAIN, {"Cap On Liability": y_cap, "Non-Compete": y_nc, "Notice": y_rare}
    )


CONTRACT = (
    "This Agreement is made between A and B. Payment is due within thirty days of invoice. "
    "In no event shall total liability exceed the fees paid in the prior twelve months. "
    "The parties will meet quarterly to review progress."
)


def test_finds_the_liability_cap_and_marks_little_text():
    r = reading_list(CONTRACT, model(), k=2)
    types = [f["type"] for f in r["found"]]
    assert "Cap On Liability" in types and "Non-Compete" not in types
    cap = next(f for f in r["found"] if f["type"] == "Cap On Liability")
    assert "liability" in r["units"][cap["sentences"][0]]["text"].lower()
    assert 0 < r["share_to_read"] < 0.8


def test_absence_is_never_asserted():
    md = markdown(reading_list(CONTRACT, model()), "c.txt")
    assert "Not found by the model: confirm by reading" in md and "Non-Compete" in md
    assert "not legal advice" in md


def test_offsets_point_into_the_text():
    r = reading_list(CONTRACT, model())
    for f in r["found"]:
        for i in f["sentences"]:
            u = r["units"][i]
            assert " ".join(CONTRACT[u["start"] : u["end"]].split()) == u["text"]
