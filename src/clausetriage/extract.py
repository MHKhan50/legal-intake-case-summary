"""Rule-based extraction that needs no model: dates and deadlines, money (caps, fees, penalties), what changed
between two versions, a risk score per finding, suggested wording for a lawyer to consider, a contracts register,
renewal reminders, a short plain-language summary (English and Urdu), PDF and Word input, and an access log.

This is a review aid for a lawyer, not legal advice.
"""

from __future__ import annotations

import csv
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

from .playbook import days, law

MONTHS = {
    m: i
    for i, m in enumerate(
        [
            "january",
            "february",
            "march",
            "april",
            "may",
            "june",
            "july",
            "august",
            "september",
            "october",
            "november",
            "december",
        ],
        1,
    )
}
DATE = re.compile(
    r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(january|february|march|april|may|june|july|august|september|october|november|"
    r"december)\s*,?\s+(\d{4})\b|\b(january|february|march|april|may|june|july|august|september|october|november|"
    r"december)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b|\b(\d{4})-(\d{2})-(\d{2})\b|\b(\d{1,2})/(\d{1,2})/(\d{4})\b",
    re.I,
)
MONEY = re.compile(
    r"(?:£|\$|€|GBP|USD|EUR|PKR|Rs\.?)\s?(\d[\d,]*(?:\.\d+)?)(?:\s?(million|m|k|thousand))?|"
    r"(\d[\d,]*(?:\.\d+)?)\s?(?:pounds|dollars|euros|rupees)",
    re.I,
)
KINDS = [
    ("cap", r"liabilit|cap|aggregate|exceed"),
    ("penalty", r"liquidated|penalt|damages|late"),
    ("fee", r"fee|price|charge|payment|pay"),
    ("deposit", r"deposit|retention"),
]


def sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"(?<=[.;])\s+(?=[A-Z(0-9])", " ".join(text.split())) if len(s.strip()) > 8]


def _date(m) -> Optional[date]:
    g = m.groups()
    try:
        if g[0]:
            return date(int(g[2]), MONTHS[g[1].lower()], int(g[0]))
        if g[3]:
            return date(int(g[5]), MONTHS[g[3].lower()], int(g[4]))
        if g[6]:
            return date(int(g[6]), int(g[7]), int(g[8]))
        return date(int(g[11]), int(g[10]), int(g[9]))  # UK order: day/month/year
    except (ValueError, KeyError):
        return None


def _role(before: str) -> str:
    low = before.lower()
    hits = [
        (low.rfind(w), r)
        for w, r in (
            ("commenc", "start"),
            ("effective", "start"),
            ("start", "start"),
            ("expir", "end"),
            ("terminat", "end"),
            ("end", "end"),
            ("renew", "renewal"),
            ("notice", "notice"),
            ("pay", "payment"),
            ("due", "payment"),
        )
    ]
    hits = [h for h in hits if h[0] >= 0]
    return max(hits)[1] if hits else "other"


def dates(text: str) -> List[Dict]:
    """Every date and period with the sentence it sits in, and a guess at its role (start, end, renewal, notice)."""
    out = []
    for s in sentences(text):
        for m in DATE.finditer(s):
            d = _date(m)
            if d:
                out.append(
                    {"date": d.isoformat(), "role": _role(s[max(0, m.start() - 60) : m.start()]), "sentence": s[:300]}
                )
        n = days(s)
        if n and not DATE.search(s):
            out.append({"period_days": n, "role": _role(s), "sentence": s[:300]})
    return out


def money(text: str) -> List[Dict]:
    out = []
    for s in sentences(text):
        for m in MONEY.finditer(s):
            raw = (m.group(1) or m.group(3) or "").replace(",", "")
            if not raw:
                continue
            v = float(raw)
            mult = (m.group(2) or "").lower()
            v *= 1_000_000 if mult in ("million", "m") else 1000 if mult in ("k", "thousand") else 1
            kind = next((k for k, rx in KINDS if re.search(rx, s, re.I)), "amount")
            out.append({"amount": v, "text": m.group(0), "kind": kind, "sentence": s[:300]})
    return out


def compare(old: str, new: str) -> List[Dict]:
    """Sentences added, removed or changed between two versions, with the old and new wording."""
    a, b = sentences(old), sentences(new)
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    out = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        if op == "replace":
            for k in range(max(i2 - i1, j2 - j1)):
                o = a[i1 + k] if i1 + k < i2 else ""
                n = b[j1 + k] if j1 + k < j2 else ""
                out.append({"change": "changed" if o and n else "removed" if o else "added", "old": o, "new": n})
        elif op == "delete":
            out += [{"change": "removed", "old": x, "new": ""} for x in a[i1:i2]]
        else:
            out += [{"change": "added", "old": "", "new": x} for x in b[j1:j2]]
    return out


WEIGHT = {"deviation": 3, "confirm": 2, "no value": 2, "present": 1, "ok": 0}
IMPORTANCE = {
    "Uncapped Liability": 3,
    "Cap On Liability": 3,
    "Governing Law": 2,
    "Liquidated Damages": 2,
    "Non-Compete": 2,
    "Termination For Convenience": 2,
    "Notice Period To Terminate Renewal": 1,
    "Renewal Term": 1,
}


def risk(findings: List[Dict]) -> List[Dict]:
    """A score per playbook finding (status weight x how much the clause matters), highest first, and a total out
    of 100 for the contract."""
    rows = []
    for f in findings:
        s = WEIGHT.get(f.get("status", ""), 1) * IMPORTANCE.get(f.get("clause", ""), 1)
        rows.append({**f, "risk": s})
    rows.sort(key=lambda r: -r["risk"])
    worst = sum(3 * IMPORTANCE.get(f.get("clause", ""), 1) for f in findings) or 1
    total = round(100 * sum(r["risk"] for r in rows) / worst)
    return rows + [{"clause": "TOTAL", "risk": total}]


SUGGEST = {
    "Uncapped Liability": "Consider capping all liability at the fees paid in the 12 months before the claim, "
    "with the usual exclusions (fraud, death or personal injury caused by negligence).",
    "Cap On Liability": "Consider adding a liability cap, for example the fees paid in the preceding 12 months.",
    "Governing Law": "Consider the law of England and Wales (or Scotland) and the matching courts.",
    "Non-Compete": "Consider limiting the restriction to 12 months and to the services actually provided.",
    "Notice Period To Terminate Renewal": "Consider a notice period of no more than 90 days before renewal.",
    "Renewal Term": "Consider renewals of no more than 12 months each.",
    "Termination For Convenience": "Consider a right to end the contract on written notice (for example 30 days).",
    "Liquidated Damages": "Consider whether the sum is a genuine pre-estimate of loss; ask for a cap.",
}


def suggestions(findings: List[Dict]) -> List[Dict]:
    """Wording ideas for a lawyer to consider where the playbook found a deviation or a missing clause."""
    return [
        {"clause": f["clause"], "suggestion": SUGGEST[f["clause"]], "because": f.get("status", "")}
        for f in findings
        if f.get("status") in ("deviation", "confirm") and f.get("clause") in SUGGEST
    ]


def register(folder: Path) -> List[Dict]:
    """One row per contract (.txt, .docx, .pdf) in a folder: parties line, governing law, start and end dates,
    renewal, biggest amount."""
    rows = []
    for p in sorted(Path(folder).iterdir()):
        if p.suffix.lower() not in (".txt", ".docx", ".pdf"):
            continue
        text = read_any(p)
        ds = dates(text)
        start = next((d["date"] for d in ds if d.get("role") == "start" and "date" in d), "")
        end = next((d["date"] for d in ds if d.get("role") == "end" and "date" in d), "")
        renew = re.search(r"renew\w*\s+automatic|automatic\w*\s+renew|tacit\w* renew|rolling basis", text, re.I)
        amounts = money(text)
        parties = next((s for s in sentences(text)[:5] if re.search(r"\bbetween\b", s, re.I)), "")
        rows.append(
            {
                "file": p.name,
                "parties": parties[:160],
                "governing_law": law(text) or "",
                "start": start,
                "end": end,
                "auto_renews": bool(renew),
                "largest_amount": max((a["amount"] for a in amounts), default=""),
            }
        )
    return rows


def reminders(rows: List[Dict], notice_days: int = 90) -> str:
    """Calendar file: a reminder before each contract's end date, early enough to give notice."""
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ClauseTriage//renewals//EN"]
    for r in rows:
        if not r.get("end"):
            continue
        end = date.fromisoformat(r["end"])
        when = end - timedelta(days=notice_days + 14)
        lines += [
            "BEGIN:VEVENT",
            f"UID:{r['file']}-{end:%Y%m%d}",
            f"DTSTAMP:{when:%Y%m%d}T090000",
            f"DTSTART;VALUE=DATE:{when:%Y%m%d}",
            f"SUMMARY:Contract {r['file']} ends {end:%d %b %Y}: decide on renewal or notice",
            "END:VEVENT",
        ]
    return "\r\n".join(lines + ["END:VCALENDAR"]) + "\r\n"


def client_summary(findings: List[Dict], text: str, lang: str = "en") -> str:
    """A few plain lines for the client about the main points; the lawyer reviews before it is sent."""
    gl = law(text)
    dev = [f["clause"] for f in findings if f.get("status") == "deviation"]
    miss = [f["clause"] for f in findings if f.get("status") == "confirm"]
    if lang == "ur":
        lines = ["معاہدے کا مختصر خلاصہ (وکیل کی جانچ سے پہلے):", f"- لاگو قانون: {gl or 'واضح نہیں'}"]
        if dev:
            lines.append("- یہ شقیں آپ کی پالیسی سے مختلف ہیں: " + "، ".join(dev))
        if miss:
            lines.append("- یہ شقیں نہیں ملیں، وکیل پڑھ کر تصدیق کرے گا: " + "، ".join(miss))
        lines.append("یہ قانونی مشورہ نہیں؛ حتمی رائے وکیل کی ہے۔")
    else:
        lines = ["Short summary of the contract (before the lawyer's review):", f"- Governing law: {gl or 'not clear'}"]
        if dev:
            lines.append("- Clauses outside your usual positions: " + ", ".join(dev))
        if miss:
            lines.append("- Clauses not found (the lawyer will confirm by reading): " + ", ".join(miss))
        lines.append("This is not legal advice; the lawyer gives the final view.")
    return "\n".join(lines) + "\n"


def read_any(path: Path) -> str:
    p = Path(path)
    if p.suffix.lower() == ".docx":
        from docx import Document

        return "\n".join(x.text for x in Document(str(p)).paragraphs)
    if p.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader

            text = "\n".join(pg.extract_text() or "" for pg in PdfReader(str(p)).pages)
        except ImportError:
            text = ""
        if len(text.strip()) < 50 and shutil.which("pdftoppm") and shutil.which("tesseract"):
            with tempfile.TemporaryDirectory() as d:
                subprocess.run(["pdftoppm", "-r", "300", "-png", str(p), f"{d}/p"], check=True, capture_output=True)
                text = "\n".join(
                    subprocess.run(["tesseract", str(x), "-"], capture_output=True, text=True).stdout
                    for x in sorted(Path(d).glob("p*.png"))
                )
        return text
    return p.read_text(encoding="utf-8", errors="replace")


def log(path: Path, user: str, contract: str, action: str) -> None:
    p = Path(path)
    prev = "0" * 64
    if p.exists() and p.read_text().strip():
        prev = json.loads(p.read_text().splitlines()[-1])["hash"]
    body = {
        "at": datetime.now().isoformat(timespec="seconds"),
        "user": user,
        "contract": contract,
        "action": action,
        "prev": prev,
    }
    body["hash"] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(body) + "\n")


def write_csv(path: Path, rows: List[Dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["file"])
        w.writeheader()
        w.writerows(rows)
