from clausetriage import playbook as pb


def test_periods_and_law():
    assert pb.days("for a period of two (2) years after termination") == 730
    assert pb.days("upon thirty (30) days' prior written notice") == 30
    assert pb.days("at least 60 days before the end of the term, or 6 months") == 180
    assert pb.days("no period here") is None
    assert pb.law("governed by the laws of the State of New York, without regard") == "New York"
    assert pb.law("construed under the laws of England and Wales.") == "England and Wales"


UNITS = [{"text": "This Agreement is governed by the laws of the State of Delaware.", "start": 0, "end": 63},
         {"text": "Distributor shall not compete for a period of two (2) years after termination.", "start": 64,
          "end": 142},
         {"text": "Either party may stop renewal on thirty (30) days written notice.", "start": 143, "end": 208},
         {"text": "Liability shall not exceed the fees paid.", "start": 209, "end": 250}]
FOUND = [{"type": "Governing Law", "sentences": [0], "score": 2.0},
         {"type": "Non-Compete", "sentences": [1], "score": 1.5},
         {"type": "Notice Period To Terminate Renewal", "sentences": [2], "score": 1.0},
         {"type": "Cap On Liability", "sentences": [3], "score": 1.0}]


def test_review_states():
    rows = {r["type"]: r for r in pb.review(FOUND, [], UNITS, pb.DEFAULT)}
    assert rows["Governing Law"]["state"] == "deviation" and rows["Governing Law"]["value"] == "Delaware"
    assert rows["Non-Compete"]["state"] == "deviation" and rows["Non-Compete"]["value"] == 730
    assert rows["Notice Period To Terminate Renewal"]["state"] == "ok"
    assert rows["Cap On Liability"]["state"] == "present"
    assert rows["Termination For Convenience"]["state"] == "confirm"          # never says absent
    assert rows["Uncapped Liability"]["state"] == "ok"                        # a flag rule: not found is fine


def test_markdown_orders_deviations_first_and_disclaims():
    md = pb.markdown(pb.review(FOUND, [], UNITS, pb.DEFAULT), "x.txt")
    lines = [ln for ln in md.splitlines() if ln.startswith("| ") and "Clause" not in ln]
    assert "deviation" in lines[0] and "not legal advice" in md and "Deviations, quoted" in md
