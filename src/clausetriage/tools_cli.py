"""python -m clausetriage.tools_cli check CONTRACT [--old OLD_VERSION] [--findings playbook_findings.json] [--lang ur]
python -m clausetriage.tools_cli register FOLDER [--notice-days 90]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import extract as E


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="clausetriage.tools_cli")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="dates, money, changes since the old version, risk and suggestions")
    c.add_argument("contract", type=Path, help=".txt, .docx or .pdf")
    c.add_argument("--old", type=Path, help="the previous version, to list what changed")
    c.add_argument("--findings", type=Path, help="playbook findings as JSON (from the review), for risk and ideas")
    c.add_argument("--lang", default="en", choices=["en", "ur"])
    c.add_argument("--user", default="lawyer")
    c.add_argument("--out", type=Path, default=Path("out"))
    lc = sub.add_parser("local", help="UK (GDPR, liability cap, termination) and Pakistan (Contract Act 1872) "
                        "points, and a Word copy with each point highlighted and commented")
    lc.add_argument("contract", type=Path)
    lc.add_argument("--docx", action="store_true", help="also write the marked Word copy")
    lc.add_argument("--profile", choices=["uk-pk", "tender", "masmatix"], default="uk-pk",
                    help="tender: a bidder's points (used by KÂTİP); masmatix: a software supplier's points")
    lc.add_argument("--out", type=Path, default=Path("out"))
    r = sub.add_parser("register", help="one row per contract in a folder, and renewal reminders")
    r.add_argument("folder", type=Path)
    r.add_argument("--notice-days", type=int, default=90)
    r.add_argument("--owners", type=Path, help="CSV of file,owner: who looks after each contract")
    r.add_argument("--out", type=Path, default=Path("out"))
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    if a.cmd == "local":
        from . import local

        text = E.read_any(a.contract)
        if a.profile == "uk-pk":
            found = local.find(text)
            md = a.out / f"{a.contract.stem}_uk_pk.md"
            md.write_text(local.markdown(found, a.contract.name), encoding="utf-8")
        else:
            found = local.find_profile(text, a.profile)
            md = a.out / f"{a.contract.stem}_{a.profile}.md"
            md.write_text(local.profile_markdown(found, a.contract.name, a.profile), encoding="utf-8")
        print(f"{len(found)} points; written to {md}")
        if a.docx:
            out = local.marked_docx(text, found, a.out / f"{a.contract.stem}_marked.docx")
            print(f"marked Word copy written to {out}")
        return 0
    if a.cmd == "register":
        rows = E.register(a.folder)
        if a.owners:
            import csv

            with open(a.owners, encoding="utf-8") as f:
                owner = {r[0].strip(): r[1].strip() for r in csv.reader(f) if len(r) >= 2}
            for r in rows:
                r["owner"] = owner.get(r["file"], "")
        from datetime import date, timedelta

        for r in rows:
            r["give_notice_by"] = (date.fromisoformat(r["end"]) - timedelta(days=a.notice_days)).isoformat() \
                if r.get("end") else ""
        rows.sort(key=lambda r: r["give_notice_by"] or "9999")
        E.write_csv(a.out / "contracts_register.csv", rows)
        (a.out / "renewals.ics").write_text(E.reminders(rows, a.notice_days), encoding="utf-8")
        print(f"{len(rows)} contracts; written to {a.out}/contracts_register.csv and renewals.ics")
        return 0
    text = E.read_any(a.contract)
    lines = [f"# {a.contract.name}", "", "## Dates and periods", ""]
    lines += [
        f"- {d.get('date') or str(d.get('period_days')) + ' days'} ({d['role']}): {d['sentence']}"
        for d in E.dates(text)
    ] or ["- none found"]
    lines += ["", "## Money", ""] + (
        [f"- {m['text']} ({m['kind']}): {m['sentence']}" for m in E.money(text)] or ["- none found"]
    )
    if a.old:
        ch = E.compare(E.read_any(a.old), text)
        lines += ["", f"## Changes since {a.old.name} ({len(ch)})", ""]
        for x in ch:
            lines.append(
                f"- **{x['change']}**: "
                + (f"~~{x['old']}~~ → {x['new']}" if x["change"] == "changed" else x["new"] or x["old"])
            )
    findings = json.loads(a.findings.read_text()) if a.findings else []
    if findings:
        rk = E.risk(findings)
        lines += ["", f"## Risk (total {rk[-1]['risk']}/100)", ""]
        lines += [f"- {x['clause']}: {x.get('status')} (score {x['risk']})" for x in rk[:-1] if x["risk"]]
        sg = E.suggestions(findings)
        if sg:
            lines += ["", "## Wording to consider (for the lawyer)", ""] + [
                f"- {s['clause']}: {s['suggestion']}" for s in sg
            ]
    lines += ["", "A review aid for a lawyer, not legal advice."]
    (a.out / f"{a.contract.stem}_check.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (a.out / f"{a.contract.stem}_client_summary.md").write_text(
        E.client_summary(findings, text, a.lang), encoding="utf-8"
    )
    E.log(a.out / "access_log.jsonl", a.user, a.contract.name, "check")
    print(f"written to {a.out}/{a.contract.stem}_check.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
