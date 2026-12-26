"""Parse data/Players.pdf into data/players.csv (nothing is invented: missing = empty).
Usage: python scripts/parse_players_pdf.py [pdf_path] [csv_path]"""
from __future__ import annotations

import csv
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOB_RE = re.compile(r"\b(\d{1,2}-[A-Za-z]{3}-\d{2})\b")
HAND_RE = re.compile(r"\b(Right|Left)_[Hh]and\b")
SKILL_RE = re.compile(
    r"\b(?:(?:Right|Left)-arm\s+(?:fast-medium|medium-fast|offbreak|fast|medium|bowler)|"
    r"Slow\s+left-arm\s+(?:orthodox|chinaman)|Legbreak(?:\s+googly)?|NULL)\b", re.I)
COUNTRY_FIXES = {"Zimbabwea": "Zimbabwe"}  # PDF typo (the trailing 'a' is a stray character)


def parse_dob(text: str) -> str:
    d = datetime.strptime(text.title(), "%d-%b-%y")
    if d.year > 2030:  # %y pivots at 68; no player here is born after 2000
        d = d.replace(year=d.year - 100)
    return d.date().isoformat()


def parse_line(line: str) -> dict | None:
    line = line.strip()
    if not line or line.startswith("Player_Name"):
        return None
    dob, hand, skill = DOB_RE.search(line), HAND_RE.search(line), SKILL_RE.search(line)
    cuts = [m.start() for m in (dob, hand, skill) if m]
    name = line[: min(cuts)].strip() if cuts else line
    end = max([m.end() for m in (dob, hand, skill) if m] or [len(name)])
    country = COUNTRY_FIXES.get(line[end:].strip(), line[end:].strip())
    skill_txt = None
    if skill and skill.group(0).upper() != "NULL":
        s = " ".join(skill.group(0).split()).lower()
        skill_txt = s[0].upper() + s[1:]
    return {
        "Player_Name": " ".join(name.split()),
        "DOB": parse_dob(dob.group(1)) if dob else "",
        "Batting_Hand": f"{hand.group(1).title()} Hand" if hand else "",
        "Bowling_Skill": skill_txt or "",
        "Country": country,
    }


def main() -> int:
    pdf = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "Players.pdf"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "data" / "players.csv"
    if not pdf.exists():
        print(f"ERROR: PDF not found: {pdf}", file=sys.stderr); return 1
    from pypdf import PdfReader
    text = "\n".join(p.extract_text(extraction_mode="layout") or "" for p in PdfReader(str(pdf)).pages)
    rows, seen = [], {}
    for line in text.splitlines():
        r = parse_line(line)
        if not r or not r["Player_Name"]:
            continue
        key = r["Player_Name"].lower()
        score = sum(bool(v) for v in r.values())
        if key in seen:  # duplicate record: keep the more complete one
            if score > seen[key][0]:
                rows[seen[key][1]] = r; seen[key] = (score, seen[key][1])
            continue
        seen[key] = (score, len(rows)); rows.append(r)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"Parsed {len(rows)} unique players -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
