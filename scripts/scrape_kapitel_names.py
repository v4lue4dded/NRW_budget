#!/usr/bin/env python3
"""Scrape Kapitel names per year from the portal's per-Einzelplan pages (daten/html/hp_XX.html).

The Rohdaten carry only codes. Each hp_XX.html lists every Kapitel of that Einzelplan as two links to
the same kapNNN.pdf: the code ("05.010") and the name ("Ministerium"). For each year the regular plan
is read first and the Nachtrag editions are overlaid, so renamed or new Kapitel from a Nachtrag win.

A Nachtrag page lists only the Kapitel it amends, so Kapitel that moved between Einzelpläne in a
reorganisation year (2017, 2022) are missing there. Two fallbacks fill them, in this order: the
bookmarks of the year's Gesamtdokument PDFs ("05 310 Öffentliche Grundschulen"), then the name of
the same code in the nearest other year. Whatever is still unresolved takes a row from
data/code_lists/kapitel_names_overrides.csv (hand-checked, e.g. matched by identical Titel sets).
The `source` column says which: portal, pdf, fallback:YYYY, or the override's own source text.

Output: data/code_lists/kapitel_names.csv with columns jahr, edition, einzelplan, kapitel, name, source,
covering every Kapitel that appears in data/haushaltsplan_rohdaten_2013-2027.csv (last edition per year).
Needs pypdf for the PDF fallback. Usage: python3 scripts/scrape_kapitel_names.py [first_year] [last_year]
"""
import csv, glob, html, os, re, sys, urllib.request

BASE = "https://www.haushalt.fm.nrw.de/daten/hh{slug}.ges/daten/html/"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data", "code_lists", "kapitel_names.csv")
y0, y1 = (int(sys.argv[1]) if len(sys.argv) > 1 else 2013), (int(sys.argv[2]) if len(sys.argv) > 2 else 2027)

def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
            return r.read().decode("utf-8", "replace")
    except Exception:
        return None

link_re = re.compile(r'<a[^>]+href="[^"]*?/hh(\d\d)/kap(\d{3})\w?\.pdf"[^>]*>(.*?)</a>', re.I | re.S)
code_re = re.compile(r"^\d\d\.\d{3}\w?$")

def kapitel_of(slug):
    index = get(BASE.format(slug=slug) + "hp.html")
    if index is None: return None
    found = {}
    for ep in sorted(set(re.findall(r'hp_(\d\d)\.html', index))):
        page = get(BASE.format(slug=slug) + f"hp_{ep}.html")
        if page is None: continue
        pending = {}
        for ep2, kap, text in link_re.findall(page):
            text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text))).strip()
            key = (ep2, kap)
            if code_re.match(text): pending.setdefault(key, [None, None])[0] = text
            else: pending.setdefault(key, [None, None])[1] = text
        for (ep2, kap), (code, name) in pending.items():
            if name: found[(ep2, kap)] = name
    return found

def label(slug):
    y, _, n = slug.partition("_")
    return f"{y}_Nachtrag_{n}" if n else (f"{y}_Entwurf" if y == "2027" else y)

def pdf_kapitel(slug):
    """Kapitel names from the bookmarks of the edition's Gesamtdokument, if present."""
    try:
        from pypdf import PdfReader
    except ImportError:
        return {}
    found = {}
    for f in glob.glob(os.path.join(HERE, "..", "data", "haushaltsplan", label(slug), "*.pdf")):
        if not re.search(r"gesamt", os.path.basename(f), re.I): continue
        def walk(items):
            for it in items:
                if isinstance(it, list): walk(it)
                else:
                    m = re.match(r"^(\d\d) (\d{3})\w? (.+)$", (it.title or "").strip())
                    if m: found[(m.group(1), m.group(2))] = re.sub(r"\s+", " ", m.group(3)).strip()
        try: walk(PdfReader(f).outline)
        except Exception as e: print(f"  pdf outline failed for {f}: {e}", file=sys.stderr)
    return found

# Kapitel that must be named: every (year, einzelplan, kapitel) in the last edition of each year
CSV = os.path.join(HERE, "..", "data", "haushaltsplan_rohdaten_2013-2027.csv")
needed = {}
for r in csv.DictReader(open(CSV, encoding="utf-8")):
    if r["letzte_fassung"] == "1": needed.setdefault(int(r["jahr"]), set()).add((r["einzelplan"], r["kapitel"]))

per_year = {}   # year -> {(ep,kap): (name, source)}
for y in range(y0, y1 + 1):
    names, used, slugs = {}, [], []
    for n in range(0, 6):
        slug = f"{y}" if n == 0 else f"{y}_{n}"
        found = kapitel_of(slug)
        if found is None: continue
        slugs.append(slug); used.append(slug); names.update({k: (v, "portal") for k, v in found.items() if k[1] != "000"})
    missing = [k for k in needed.get(y, ()) if k not in names]
    if missing:
        pdfn = {}
        for slug in slugs: pdfn.update(pdf_kapitel(slug))
        for k in missing:
            if k in pdfn: names[k] = (pdfn[k], "pdf")
    per_year[y] = names
    still = [k for k in needed.get(y, ()) if k not in names]
    print(f"{y}: {len(names)} Kapitel from {used}; pdf-filled {len(missing) - len(still)}, still missing {len(still)}", file=sys.stderr)

OVERRIDES = os.path.join(os.path.dirname(OUT), "kapitel_names_overrides.csv")
overrides = {}
if os.path.exists(OVERRIDES):
    for r in csv.DictReader(open(OVERRIDES, encoding="utf-8")):
        overrides[(int(r["jahr"]), (r["einzelplan"], r["kapitel"]))] = (r["name"], r["source"])
rows = []; unresolved = []
for y in range(y0, y1 + 1):
    names = per_year[y]
    for k in sorted(needed.get(y, ())):
        if k in names: continue
        cands = sorted((abs(oy - y), -oy, oy) for oy, on in per_year.items() if k in on and on[k][1] == "portal")
        if cands:
            oy = cands[0][2]; names[k] = (per_year[oy][k][0], f"fallback:{oy}")
        elif (y, k) in overrides:
            names[k] = overrides[(y, k)]
        else:
            unresolved.append((y, k)); names[k] = (f"Kapitel {k[0]} {k[1]}", "unresolved")
    for (ep, kap), (name, source) in sorted(names.items()):
        rows.append([y, ep, kap, name, source])
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["jahr", "einzelplan", "kapitel", "name", "source"]); w.writerows(rows)
print(f"wrote {len(rows)} rows to {os.path.relpath(OUT)}; unresolved: {unresolved}", file=sys.stderr)
