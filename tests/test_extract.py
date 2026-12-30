import json

from clausetriage import extract as E
from clausetriage.tools_cli import main

TEXT = (
    "This Agreement is made between Acme Ltd and Beta LLP. It commences on 1 February 2026 and expires on "
    "31 January 2028. The Agreement renews automatically for successive periods of twelve (12) months unless "
    "either party gives ninety (90) days notice. The Supplier's total liability shall not exceed £250,000 in "
    "aggregate. Late delivery attracts liquidated damages of £1,000 per day. The fees are $12k per month. "
    "This Agreement is governed by the laws of England and Wales."
)
FINDINGS = [
    {"clause": "Uncapped Liability", "status": "deviation"},
    {"clause": "Governing Law", "status": "ok"},
    {"clause": "Termination For Convenience", "status": "confirm"},
]


def test_dates_money():
    d = {x.get("date"): x["role"] for x in E.dates(TEXT) if "date" in x}
    assert d == {"2026-02-01": "start", "2028-01-31": "end"}
    assert any(x.get("period_days") == 360 for x in E.dates(TEXT))
    m = {x["amount"]: x["kind"] for x in E.money(TEXT)}
    assert m == {250000.0: "cap", 1000.0: "penalty", 12000.0: "fee"}
    assert E.dates("Due by 05/03/2027.")[0]["date"] == "2027-03-05"


def test_compare_risk_suggestions_summary():
    ch = E.compare("The fee is £10. Notice is 30 days. Old clause.", "The fee is £12. Notice is 30 days.")
    assert {c["change"] for c in ch} == {"changed", "removed"}
    rk = E.risk(FINDINGS)
    assert rk[0]["clause"] == "Uncapped Liability" and rk[-1]["clause"] == "TOTAL" and 0 < rk[-1]["risk"] <= 100
    sg = {s["clause"] for s in E.suggestions(FINDINGS)}
    assert sg == {"Uncapped Liability", "Termination For Convenience"}
    s = E.client_summary(FINDINGS, TEXT)
    assert "England and Wales" in s and "not legal advice" in s
    assert "وکیل" in E.client_summary(FINDINGS, TEXT, "ur")


def test_register_reminders_cli(tmp_path):
    folder = tmp_path / "contracts"
    folder.mkdir()
    (folder / "acme.txt").write_text(TEXT)
    rows = E.register(folder)
    assert rows[0]["end"] == "2028-01-31" and rows[0]["auto_renews"] and rows[0]["governing_law"] == "England and Wales"
    ics = E.reminders(rows)
    assert "DTSTART;VALUE=DATE:20271019" in ics
    (tmp_path / "old.txt").write_text(TEXT.replace("£250,000", "£500,000"))
    (tmp_path / "f.json").write_text(json.dumps(FINDINGS))
    assert (
        main(
            [
                "check",
                str(folder / "acme.txt"),
                "--old",
                str(tmp_path / "old.txt"),
                "--findings",
                str(tmp_path / "f.json"),
                "--out",
                str(tmp_path / "o"),
            ]
        )
        == 0
    )
    md = (tmp_path / "o" / "acme_check.md").read_text()
    assert "~~" in md and "Risk (total" in md and (tmp_path / "o" / "access_log.jsonl").exists()
    assert main(["register", str(folder), "--out", str(tmp_path / "o")]) == 0
