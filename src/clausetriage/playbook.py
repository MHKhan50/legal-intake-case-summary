"""Contract review against a playbook: the team's own positions, checked on the clauses the reading list found.

A playbook says what the team accepts, for example: governing law England and Wales or Scotland; a liability cap
must exist; no uncapped liability; non-compete at most 12 months; notice to stop an automatic renewal at most 90
days; termination for convenience wanted. For each rule the review reports one of:

    ok            the clause was found and its value is within the position
    deviation     the clause was found and its value is outside the position (the sentence is quoted)
    present       the clause was found and the rule only asks that it is present (or absent, for flags)
    no value      the clause was found but no value could be read from it: read it
    confirm       the model did not find the clause: confirm by reading, absence is never asserted

Values are read by rules from the marked sentences only (numbers as digits or words, "thirty (30) days",
"two (2) years", "laws of the State of New York"). This is a review aid for a lawyer, not legal advice: every
finding must be checked against the full clause.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional

WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "fifteen": 15,
    "eighteen": 18,
    "twenty": 20,
    "thirty": 30,
    "forty-five": 45,
    "forty five": 45,
    "sixty": 60,
    "ninety": 90,
    "hundred twenty": 120,
}
NUM = r"(\d+|" + "|".join(sorted(map(re.escape, WORDS), key=len, reverse=True)) + r")(?:\s*\(\d+\))?"
UNIT = {
    "day": 1,
    "days": 1,
    "business day": 1,
    "business days": 1,
    "month": 30,
    "months": 30,
    "year": 365,
    "years": 365,
}
PERIOD = re.compile(NUM + r"\s*(business days?|days?|months?|years?)\b", re.I)
LAW = re.compile(
    r"laws? of (?:the )?(?:[Ss]tate of |[Cc]ommonwealth of |[Pp]rovince of )?([A-Z][A-Za-z]+(?:[ ,]+(?:and )?"
    r"[A-Z][A-Za-z]+){0,3})"
)

DEFAULT = {
    "Governing Law": {"accept": ["England and Wales", "England", "Scotland"]},
    "Cap On Liability": {"required": True},
    "Uncapped Liability": {"flag": True},
    "Non-Compete": {"max_days": 365},
    "Notice Period To Terminate Renewal": {"max_days": 90},
    "Renewal Term": {"max_days": 365},
    "Termination For Convenience": {"required": True},
    "Liquidated Damages": {"flag": True},
}


def _num(s: str) -> Optional[int]:
    s = s.lower().strip()
    return int(s) if s.isdigit() else WORDS.get(s)


def days(text: str) -> Optional[int]:
    """The longest period in the sentence, in days."""
    best = None
    for m in PERIOD.finditer(text):
        n = _num(m.group(1))
        if n is not None:
            d = n * UNIT[m.group(2).lower()]
            best = d if best is None else max(best, d)
    return best


def law(text: str) -> Optional[str]:
    m = LAW.search(text)
    return re.sub(r"[ ,]+$", "", m.group(1)).strip() if m else None


def review(found: List[Dict], check: List[str], units: List[Dict], playbook: Dict) -> List[Dict]:
    by = {f["type"]: f for f in found}
    out = []
    for cat, rule in playbook.items():
        f = by.get(cat)
        if f is None:
            state = "ok" if rule.get("flag") else "confirm"
            out.append(
                {
                    "type": cat,
                    "state": state,
                    "why": "not found by the model: confirm by reading"
                    if not rule.get("flag")
                    else "not found by the model (confirm it is absent)",
                    "at": None,
                }
            )
            continue
        sent = [units[i] for i in f["sentences"]]
        text = " ".join(u["text"] for u in sent)
        at = f"chars {sent[0]['start']}-{sent[0]['end']}"
        if rule.get("flag"):
            out.append(
                {
                    "type": cat,
                    "state": "deviation",
                    "why": "present, and the playbook flags it",
                    "at": at,
                    "quote": sent[0]["text"][:300],
                }
            )
        elif "accept" in rule:
            v = law(text)
            if v is None:
                out.append({"type": cat, "state": "no value", "why": "could not read the jurisdiction", "at": at})
            else:
                ok = any(a.lower() in v.lower() or v.lower() in a.lower() for a in rule["accept"])
                out.append(
                    {
                        "type": cat,
                        "state": "ok" if ok else "deviation",
                        "value": v,
                        "at": at,
                        "why": f"{v}" + ("" if ok else f"; playbook accepts {', '.join(rule['accept'])}"),
                        **({} if ok else {"quote": sent[0]["text"][:300]}),
                    }
                )
        elif "max_days" in rule:
            v = days(text)
            if v is None:
                out.append({"type": cat, "state": "no value", "why": "no period found in the clause", "at": at})
            else:
                ok = v <= rule["max_days"]
                out.append(
                    {
                        "type": cat,
                        "state": "ok" if ok else "deviation",
                        "value": v,
                        "at": at,
                        "why": f"{v} days" + ("" if ok else f"; playbook allows at most {rule['max_days']}"),
                        **({} if ok else {"quote": sent[0]["text"][:300]}),
                    }
                )
        else:
            out.append({"type": cat, "state": "present", "why": "found", "at": at})
    order = {"deviation": 0, "no value": 1, "confirm": 2, "present": 3, "ok": 4}
    return sorted(out, key=lambda r: (order[r["state"]], r["type"]))


def load(path: Optional[str]) -> Dict:
    return json.loads(Path(path).read_text(encoding="utf-8")) if path else dict(DEFAULT)


def markdown(rows: List[Dict], title: str = "Contract") -> str:
    out = [f"# Playbook review: {title}", "", "| Clause | Result | Detail | Where |", "|---|---|---|---|"]
    out += [f"| {r['type']} | {r['state']} | {r['why']} | {r['at'] or '-'} |" for r in rows]
    quotes = [r for r in rows if r.get("quote")]
    if quotes:
        out += ["", "## Deviations, quoted", ""] + [f"- **{r['type']}** ({r['at']}): {r['quote']}" for r in quotes]
    out += [
        "",
        "Review aid for a lawyer, not legal advice. Check every finding against the full clause; a clause "
        "the model did not find may still be in the contract.",
        "",
    ]
    return "\n".join(out)
