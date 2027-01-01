from pathlib import Path

from clausetriage import local

EX = Path(__file__).resolve().parents[1] / "examples"


def test_masmatix_profile_flags_ip_assignment_and_indemnity():
    f = local.find_profile((EX / "client_contract_masmatix.txt").read_text(), "masmatix")
    pts = {x["point"] for x in f}
    assert {"Intellectual property", "Indemnity", "Acceptance", "Liability cap", "Data protection",
            "Payment milestones"} <= pts
    md = local.profile_markdown(f, "contract", "masmatix")
    assert "## Change requests\n- not found by the rules" in md


def test_tender_profile_flags_bid_risks():
    f = local.find_profile((EX / "tender_terms.txt").read_text(), "tender")
    pts = {x["point"] for x in f}
    assert {"Termination for convenience", "Liquidated damages", "Insurance levels", "Unlimited or high liability",
            "Payment terms", "TUPE"} <= pts
