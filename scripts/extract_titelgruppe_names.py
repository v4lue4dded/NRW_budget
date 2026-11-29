#!/usr/bin/env python3
"""Extract Titelgruppe names from a Gesamtdokument PDF.

In the printed plan each Titelgruppe starts with a line "Titelgruppe NN" followed by its name,
sometimes wrapped over two or three lines. The current Kapitel is tracked from "Kapitel EE KKK"
lines. Output: data/code_lists/titelgruppe_names.csv (einzelplan, kapitel, titelgruppe, name, source).
Usage: python3 scripts/extract_titelgruppe_names.py data/haushaltsplan/2026/HHP-2026-Gesamtdokument.pdf 2026
Needs pypdf. Takes a few minutes for a 3,700-page document.
"""
import csv, os, re, sys
from pypdf import PdfReader
pdf, year = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data", "code_lists", "titelgruppe_names.csv")
kap_re = re.compile(r"Kapitel\s+(\d\d)\s+(\d{3})\b")
tg_re = re.compile(r"^\s*Titelgruppe\s+(\d\d)\s*$")
stop_re = re.compile(r"^\s*(\d{3}\s*\d\d\s|\d+\.\s|Die Ausgaben|Zu Titelgruppe|Summe|Haushaltsvermerk|Erläuterung)")
names = {}; cur = None
r = PdfReader(pdf)
for i, pg in enumerate(r.pages):
    lines = [l.strip() for l in (pg.extract_text() or "").splitlines()]
    for j, ln in enumerate(lines):
        m = kap_re.search(ln)
        if m: cur = (m.group(1), m.group(2))
        m = tg_re.match(ln)
        if m and cur:
            name = ""
            for nxt in lines[j + 1:j + 4]:
                if not nxt or stop_re.match(nxt): break
                name = (name[:-1] + nxt) if name.endswith("-") and nxt[:1].islower() else (name + " " + nxt).strip()
                if not nxt.endswith("-") and not nxt.endswith(" und") and not nxt.endswith(" für"): break
            key = (cur[0], cur[1], m.group(1))
            if name and key not in names: names[key] = name
    if i % 500 == 0: print(f"  page {i}/{len(r.pages)}, {len(names)} names", file=sys.stderr)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["einzelplan", "kapitel", "titelgruppe", "name", "source"])
    for (ep, kap, tg), name in sorted(names.items()): w.writerow([ep, kap, tg, name, f"pdf:{year}"])
print(f"wrote {len(names)} Titelgruppe names to {os.path.relpath(OUT)}", file=sys.stderr)
