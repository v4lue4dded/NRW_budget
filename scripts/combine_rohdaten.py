#!/usr/bin/env python3
"""Combine every Rohdaten spreadsheet (data/haushaltsplan/*/*.xlsx) into one CSV with zero-padded codes.

Each edition (Haushaltsplan, Nachtrag, Entwurf) is a complete snapshot of the whole budget, so the
output has one row per edition x Titel. Codes are written as zero-padded strings:
Einzelplan 2 digits, Kapitel 3, Gruppe 3, Zählnummer 2, Funktion 3. `titelgruppe` is the Zählnummer
when it is 60 or higher (titles in a Titelgruppe carry its number as Zählnummer), otherwise empty.

Usage: python3 scripts/combine_rohdaten.py [output.csv]
Stdlib only (reads .xlsx via zipfile + xml). The .xlsx files are LibreOffice conversions of the
ministry's .xls files, see README section 4.
"""
import csv, glob, os, re, sys, zipfile, collections
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data", "haushaltsplan")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "data", "haushaltsplan_rohdaten_2013-2027.csv")
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
RELNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
EXPECTED_HEADER = ["Einzelplan", "Kapitel", "Gruppe", "Zählnummer", "Funktion",
                   "Ansatz Y in Euro", "Ansatz Y-1 in Euro", "Ist Y-2 in Euro",
                   "Verpflichtungsermächtigung in Euro", "Zweckbestimmung"]

def read_xlsx(path):
    z = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
            shared.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    rid = wb.find("m:sheets/m:sheet", NS).get(RELNS + "id")
    target = next(r.get("Target") for r in rels if r.get("Id") == rid)
    target = target[1:] if target.startswith("/") else "xl/" + target
    rows = []
    for row in ET.fromstring(z.read(target)).iter("{%s}row" % NS["m"]):
        vals = {}
        for c in row.findall("m:c", NS):
            col = re.match(r"[A-Z]+", c.get("r")).group(0)
            idx = 0
            for ch in col: idx = idx * 26 + (ord(ch) - 64)
            t = c.get("t"); v = c.find("m:v", NS)
            if t == "s": val = shared[int(v.text)]
            elif t == "inlineStr": val = "".join(x.text or "" for x in c.iter("{%s}t" % NS["m"]))
            elif v is None or v.text is None: val = None
            elif t == "str": val = v.text
            else:
                val = float(v.text); val = int(val) if val.is_integer() else val
            vals[idx - 1] = val
        if vals: rows.append([vals.get(i) for i in range(max(vals) + 1)])
    return rows

def edition_info(dirname):
    y, _, rest = dirname.partition("_")
    year = int(y)
    if rest.startswith("Nachtrag"): return year, int(rest.split("_")[1]), "Nachtrag"
    if rest == "Entwurf": return year, 0, "Entwurf"
    return year, 0, "Plan"

def pad(v, width, label, edition):
    if not isinstance(v, int) or v < 0 or len(str(v)) > width:
        raise SystemExit(f"{edition}: unexpected {label} value {v!r}")
    return str(v).zfill(width)

def num(v):
    return "" if v is None else v

files = sorted(f for f in glob.glob(os.path.join(DATA, "*", "*.xlsx")) if not os.path.basename(f).startswith("~$"))
editions = [(os.path.basename(os.path.dirname(f)), f) for f in files]
by_year = collections.defaultdict(list)
for ed, _ in editions: by_year[edition_info(ed)[0]].append(ed)
last_of_year = {y: sorted(eds, key=lambda e: edition_info(e)[1])[-1] for y, eds in by_year.items()}

header = ["edition", "jahr", "nachtrag", "fassung", "letzte_fassung",
          "einzelplan", "kapitel", "gruppe", "zaehlnummer", "funktion", "titel", "titelgruppe",
          "ansatz_jahr", "ansatz_vorjahr", "ist_vorvorjahr", "verpflichtungsermaechtigung", "zweckbestimmung"]
total = 0
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
with open(OUT, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n")
    w.writerow(header)
    for ed, path in editions:
        year, n, fassung = edition_info(ed)
        rows = read_xlsx(path)
        hdr = [re.sub(r"\b(20\d\d)\b", lambda m: {year: "Y", year - 1: "Y-1", year - 2: "Y-2"}[int(m.group(1))], str(h)) for h in rows[0]]
        if hdr != EXPECTED_HEADER:
            raise SystemExit(f"{ed}: unexpected header {rows[0]}")
        seen = set(); count = 0
        for r in rows[1:]:
            r = (r + [None] * 10)[:10]
            if all(v is None for v in r): continue
            ep, kap, grp, zn, fkt = (pad(r[0], 2, "Einzelplan", ed), pad(r[1], 3, "Kapitel", ed),
                                     pad(r[2], 3, "Gruppe", ed), pad(r[3], 2, "Zählnummer", ed), pad(r[4], 3, "Funktion", ed))
            key = (ep, kap, grp, zn)
            if key in seen: raise SystemExit(f"{ed}: duplicate Titel {key}")
            seen.add(key)
            w.writerow([ed, year, n, fassung, 1 if last_of_year[year] == ed else 0,
                        ep, kap, grp, zn, fkt, grp + zn, zn if int(zn) >= 60 else "",
                        num(r[5]), num(r[6]), num(r[7]), num(r[8]), (r[9] or "").strip()])
            count += 1
        total += count
        print(f"{ed:16} {count:6} rows  letzte_fassung={int(last_of_year[year] == ed)}", file=sys.stderr)
print(f"wrote {total} rows to {os.path.relpath(OUT)}", file=sys.stderr)
