"""UK and Pakistan contract points found by rules, and a Word copy with each point marked for the lawyer.

UK points: UK GDPR data-processing terms (processor, sub-processors, breach notice, international transfers), the
liability cap and what it is measured against, termination notice, and the courts or arbitration seat.
Pakistan points: the Contract Act 1872, liquidated damages and Section 74 (reasonable compensation only), the
Arbitration Act 1940, the courts named, stamp duty, and the Punjab or Sindh stamp laws.

Each finding quotes the sentence and says what a lawyer usually checks. A point not found is never reported as
absent: rules miss wording they were not written for. This is a review aid, not legal advice.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List

from .extract import sentences

RULES = [
    # (jurisdiction, point, pattern, what to check)
    ("UK", "Data processing (UK GDPR)", r"\b(UK GDPR|General Data Protection Regulation|Data Protection Act 2018|"
     r"data processor|processor shall|processing of personal data)\b",
     "Check the Article 28 terms: instructions, confidentiality, security, sub-processors, help with rights "
     "requests, deletion or return at the end, and audits."),
    ("UK", "Sub-processors", r"\bsub-?processors?\b",
     "Check whether prior written consent or notice with a right to object is required, and the flow-down of terms."),
    ("UK", "Personal data breach notice", r"\b(personal data breach|data breach|security incident)\b",
     "Check the notice time (often 24 to 72 hours) and what must be reported; the controller has 72 hours to tell "
     "the ICO."),
    ("UK", "International transfers", r"\b(international (data )?transfer|transfer\w* outside the (UK|United Kingdom)|"
     r"IDTA|international data transfer agreement|standard contractual clauses|adequacy)\b",
     "Check the transfer tool (IDTA, UK Addendum to the EU SCCs, or adequacy) and any transfer risk assessment."),
    ("UK", "Liability cap", r"\b(aggregate liability|total liability|liability .{0,40}shall not exceed|"
     r"limited to (an amount equal to|the fees|the charges))\b",
     "Check the cap amount, what it is measured against (fees paid or payable, a fixed sum), the period, and the "
     "exclusions (death or personal injury by negligence, fraud cannot be excluded under UK law)."),
    ("UK", "Termination notice", r"\b(terminate\w*|termination)\b.{0,80}\b(notice)\b",
     "Check the notice period, who may terminate, for convenience or only for breach, and cure periods."),
    ("UK", "Courts or seat", r"\b(courts of England|courts of Scotland|exclusive jurisdiction|non-exclusive "
     r"jurisdiction|LCIA|seat of (the )?arbitration)\b",
     "Check that the courts or seat match the governing law and where the client can enforce."),
    ("Pakistan", "Contract Act 1872", r"\b(Contract Act,? 1872|Pakistan Contract Act)\b",
     "The Act governs formation, consideration, breach and damages; check the governing-law clause names Pakistan."),
    ("Pakistan", "Liquidated damages (Section 74)", r"\b(liquidated damages|penalty|Section 74)\b",
     "Under Section 74 a court allows only reasonable compensation up to the stated sum, so check the amount is a "
     "genuine pre-estimate of loss."),
    ("Pakistan", "Arbitration Act 1940", r"\b(Arbitration Act,? 1940|arbitrat\w+)\b",
     "Check the seat, the number of arbitrators and how they are appointed, and the language; foreign awards fall "
     "under the Recognition and Enforcement (Arbitration Agreements and Foreign Arbitral Awards) Act 2011."),
    ("Pakistan", "Courts named", r"\bcourts? (at|of|in) (Lahore|Karachi|Islamabad|Rawalpindi|Faisalabad|Peshawar|"
     r"Quetta|Multan)\b",
     "Check the chosen courts have jurisdiction (part of the cause of action arises there) and suit the client."),
    ("Pakistan", "Stamp duty", r"\b(stamp duty|stamp paper|Stamp Act|e-stamp)\b",
     "Check the stamp duty and who pays; an unstamped or under-stamped document cannot be used in evidence until "
     "the duty and penalty are paid."),
]


PROFILES = {
    # A bidder reading a tender's contract terms (used by KÂTİP).
    "tender": [
        ("Liquidated damages", r"\b(liquidated damages|service credits?|delay payments?)\b",
         "Price the risk: the rate, the cap, and whether it is the buyer's sole remedy for delay."),
        ("Unlimited or high liability", r"\b(unlimited liability|liability .{0,60}(unlimited|shall not be limited)|"
         r"\d{3,}% of the (contract|charges)|uncapped)\b",
         "Check the cap against your insurance; ask a clarification question if liability is unlimited or above it."),
        ("Performance bond or guarantee", r"\b(performance bond|parent company guarantee|bank guarantee|"
         r"performance security|retention)\b",
         "Check the amount, who can give it, and the cost of getting it before bidding."),
        ("Payment terms", r"\b(pay\w*|invoices?)\b.{0,60}\b\d{1,3} days\b|\b\d{1,3} days\b.{0,40}\b(invoice|payment)\b",
         "UK public buyers should pay undisputed invoices within 30 days; check the days and the invoicing route."),
        ("Termination for convenience", r"\bterminat\w+ .{0,40}(for convenience|at any time|without cause)\b",
         "Check the notice and what you are paid on early termination (costs committed, demobilisation)."),
        ("TUPE", r"\b(TUPE|Transfer of Undertakings)\b",
         "Staff may transfer: ask for the employee liability information and price pensions and redundancy risk."),
        ("Insurance levels", r"\b(professional indemnity|public liability|employer'?s liability|cyber) insurance\b",
         "Check the levels asked for against your policies (KÂTİP's library lists your certificates)."),
        ("Key personnel", r"\b(key personnel|key staff|named individuals?)\b",
         "Check replacement rules and whether named staff must stay for the whole contract."),
    ],
    # Masmatix as the software supplier, reading a client's contract.
    "masmatix": [
        ("Intellectual property", r"\b(intellectual property|IPR|copyright|assign\w* .{0,30}(rights|title))\b",
         "Keep your pre-existing code and tools (background IP) and give a licence to them; assign only what is "
         "written for this client, and only after payment."),
        ("Payment milestones", r"\b(milestone|instal?ments?|deposit|upfront|payment schedule)\b",
         "Tie payments to milestones with a deposit; check the days to pay and late-payment interest."),
        ("Acceptance", r"\b(acceptance( test\w*)?|deemed accepted|sign-?off)\b",
         "Set an acceptance window (e.g. 10 working days) after which the work is deemed accepted."),
        ("Warranty", r"\b(warrant\w*|defects? (period|liability)|bug fix\w*)\b",
         "Limit the warranty to fixing defects against the agreed specification for a fixed period."),
        ("Liability cap", r"\b(aggregate liability|total liability|liability .{0,40}shall not exceed|"
         r"limited to (an amount equal to|the fees))\b",
         "Cap liability at the fees paid, and exclude indirect and consequential loss and loss of profit."),
        ("Indemnity", r"\bindemnif\w+\b",
         "Check for uncapped indemnities (often IP or data protection) and narrow them to your own breach."),
        ("Change requests", r"\b(change request|change control|variation)\b",
         "New work outside the specification should need a written change request with price and time."),
        ("Data protection", r"\b(UK GDPR|data processor|personal data|Data Protection Act 2018)\b",
         "If you handle the client's personal data, an Article 28 processor clause is needed."),
        ("Non-solicitation", r"\b(non-?solicit\w*|poach\w*|employ .{0,30} staff)\b",
         "Check the period and that it is mutual."),
        ("Source code and escrow", r"\b(source code|escrow)\b",
         "Decide whether source code is delivered, licensed or held in escrow, and when."),
    ],
}


def find_profile(text: str, profile: str) -> List[Dict]:
    """Points for a reading profile: 'tender' (a bidder) or 'masmatix' (a software supplier)."""
    out, seen = [], set()
    for sent in sentences(text):
        for point, pat, check in PROFILES[profile]:
            if (point, sent) not in seen and re.search(pat, sent, re.I):
                seen.add((point, sent))
                out.append({"jurisdiction": profile, "point": point, "sentence": sent.strip(), "check": check})
    return out


def profile_markdown(found: List[Dict], title: str, profile: str) -> str:
    head = {"tender": "points for the bid", "masmatix": "points for Masmatix as supplier"}[profile]
    lines = [f"# {title}: {head}", ""]
    for point, _, check in PROFILES[profile]:
        rows = [f for f in found if f["point"] == point]
        lines.append(f"## {point}")
        lines += [f"- \"{f['sentence']}\"" for f in rows] or ["- not found by the rules: read the contract for it"]
        lines += [f"- Check: {check}", ""]
    lines.append("A review aid, not legal advice. A point not found is not asserted to be absent.")
    return "\n".join(lines) + "\n"


def find(text: str) -> List[Dict]:
    out, seen = [], set()
    for sent in sentences(text):
        for juris, point, pat, check in RULES:
            if (point, sent) in seen:
                continue
            if re.search(pat, sent, re.I):
                seen.add((point, sent))
                out.append({"jurisdiction": juris, "point": point, "sentence": sent.strip(), "check": check})
    return out


def markdown(found: List[Dict], title: str) -> str:
    lines = [f"# {title}: UK and Pakistan points", ""]
    for juris in ("UK", "Pakistan"):
        rows = [f for f in found if f["jurisdiction"] == juris]
        lines += [f"## {juris} ({len(rows)})", ""]
        lines += [f"- **{f['point']}**: \"{f['sentence']}\"\n  - Check: {f['check']}" for f in rows] or [
            "- none found by the rules (read the contract: absence is not asserted)"]
        lines.append("")
    lines.append("A review aid for a lawyer, not legal advice.")
    return "\n".join(lines) + "\n"


def marked_docx(text: str, found: List[Dict], out: Path, author: str = "Clause Triage") -> Path:
    """A Word copy of the contract, one paragraph per sentence block, each point highlighted with a comment that
    says what to check. The original file is not changed."""
    from docx import Document
    from docx.enum.text import WD_COLOR_INDEX

    by_sentence: Dict[str, List[Dict]] = {}
    for f in found:
        by_sentence.setdefault(f["sentence"], []).append(f)
    doc = Document()
    doc.add_heading("Contract with review marks", level=1)
    doc.add_paragraph("Marked by rules for a lawyer's review; not legal advice. Comments say what to check.")
    for para in re.split(r"\n\s*\n", text.strip()):
        p = doc.add_paragraph()
        for sent in sentences(para) or [para]:
            run = p.add_run(sent.strip() + " ")
            hits = by_sentence.get(sent.strip())
            if hits:
                run.font.highlight_color = WD_COLOR_INDEX.YELLOW
                note = "\n".join(f"{h['jurisdiction']} · {h['point']}: {h['check']}" for h in hits)
                doc.add_comment(run, text=note, author=author, initials="CT")
    doc.save(out)
    return out
