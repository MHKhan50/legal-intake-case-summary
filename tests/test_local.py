from pathlib import Path

from clausetriage import local
from clausetriage.tools_cli import main

EX = Path(__file__).resolve().parents[1] / "examples" / "services_agreement_uk_pk.txt"


def test_finds_uk_and_pakistan_points():
    found = local.find(EX.read_text(encoding="utf-8"))
    points = {f["point"] for f in found}
    for p in ("Data processing (UK GDPR)", "Sub-processors", "Personal data breach notice", "Liability cap",
              "Termination notice", "Contract Act 1872", "Liquidated damages (Section 74)", "Arbitration Act 1940",
              "Courts named", "Stamp duty"):
        assert p in points, p
    cap = next(f for f in found if f["point"] == "Liability cap")
    assert "twelve (12) months" in cap["sentence"] and "death or personal injury" in cap["check"]


def test_not_found_is_not_absent():
    md = local.markdown(local.find("The parties agree to meet monthly."), "x")
    assert "absence is not asserted" in md


def test_command_writes_marked_word_copy(tmp_path):
    from docx import Document
    assert main(["local", str(EX), "--docx", "--out", str(tmp_path)]) == 0
    doc = Document(tmp_path / "services_agreement_uk_pk_marked.docx")
    assert len(list(doc.comments)) >= 8
    assert (tmp_path / "services_agreement_uk_pk_uk_pk.md").exists()


def test_register_with_owner_and_notice_date(tmp_path):
    folder = tmp_path / "c"
    folder.mkdir()
    (folder / "a.txt").write_text("This Agreement is between A and B. It starts on 1 January 2027 and ends on "
                                  "31 December 2027.")
    owners = tmp_path / "owners.csv"
    owners.write_text("a.txt,Sara\n")
    assert main(["register", str(folder), "--owners", str(owners), "--out", str(tmp_path / "o")]) == 0
    csv_text = (tmp_path / "o" / "contracts_register.csv").read_text()
    assert "Sara" in csv_text and "give_notice_by" in csv_text
