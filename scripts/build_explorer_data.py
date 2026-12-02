#!/usr/bin/env python3
"""Build data/explorer_data.json, the data behind the explorer pages v02, v03 and v04 (inlined by build_pages.py).

One record per Titel key (einzelplan, kapitel, gruppe, zaehlnummer) over the last edition of each year
2013-2027, revenue and expenditure alike, with null where the Titel does not exist in that year
(complete basis: "absent" stays distinguishable from 0). Plus name tables: Einzelplan and Kapitel
names per year, edition labels and the coalition that passed each year's final edition.

Inputs: data/haushaltsplan_rohdaten_2013-2027.csv, data/code_lists/kapitel_names.csv,
data/code_lists/titelgruppe_names.csv (optional), scripts/chart_data.json. Stdlib only. Usage: python3 scripts/build_v02_data.py
"""
import csv, json, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
CSV = os.path.join(ROOT, "data", "haushaltsplan_rohdaten_2013-2027.csv")
KAP = os.path.join(ROOT, "data", "code_lists", "kapitel_names.csv")
CD = json.load(open(os.path.join(HERE, "chart_data.json"), encoding="utf-8"))
OUT = os.path.join(ROOT, "data", "explorer_data.json")

years = [str(y) for y in CD["years"]]; yi = {y: i for i, y in enumerate(years)}
recs = {}   # key -> [ep, kap, gruppe, zn, tg, kind, name_latest, values[]]
for r in csv.DictReader(open(CSV, encoding="utf-8")):
    if r["letzte_fassung"] != "1": continue
    key = (r["einzelplan"], r["kapitel"], r["gruppe"], r["zaehlnummer"])
    rec = recs.get(key)
    if rec is None:
        rec = recs[key] = [r["einzelplan"], r["kapitel"], r["gruppe"], r["zaehlnummer"], r["titelgruppe"],
                           "E" if r["gruppe"] < "400" else "A", "", [None] * len(years), 0, r["funktion"]]
    v = float(r["ansatz_jahr"] or 0); v = int(v) if v.is_integer() else round(v, 2)
    rec[7][yi[r["jahr"]]] = v
    if int(r["jahr"]) >= rec[8]: rec[6] = r["zweckbestimmung"].strip(); rec[8] = int(r["jahr"]); rec[9] = r["funktion"]
titel = [rec[:8] + [rec[9]] for _, rec in sorted(recs.items())]

TG = os.path.join(ROOT, "data", "code_lists", "titelgruppe_names.csv")
tg_names = {}
if os.path.exists(TG):
    for r in csv.DictReader(open(TG, encoding="utf-8")):
        tg_names[r["einzelplan"] + r["kapitel"] + r["titelgruppe"]] = r["name"]
def code_list(name):
    f = os.path.join(ROOT, "data", "code_lists", name)
    return {r["code"]: r["name"] for r in csv.DictReader(open(f, encoding="utf-8"))} if os.path.exists(f) else {}
hauptgruppen, hauptfunktionen = code_list("hauptgruppen.csv"), code_list("hauptfunktionen.csv")
kap_names = collections.defaultdict(dict)
for r in csv.DictReader(open(KAP, encoding="utf-8")):
    kap_names[r["jahr"]][r["einzelplan"] + r["kapitel"]] = r["name"]
# checks: every (year, ep, kap) with a value has a name; expenditure totals match the v01 chart data
missing = set(); tot = collections.defaultdict(float)
for t in titel:
    for i, v in enumerate(t[7]):
        if v is None: continue
        if (t[0] + t[1]) not in kap_names[years[i]]: missing.add((years[i], t[0], t[1]))
        if t[5] == "A": tot[years[i]] += v
if missing: sys.exit(f"Kapitel without name: {sorted(missing)[:10]} ({len(missing)})")
for y in years:
    if abs(tot[y] - CD["totals"][y]) > 1: sys.exit(f"{y}: expenditure {tot[y]} != chart_data total {CD['totals'][y]}")

out = {
    "years": years, "editionLabel": CD["editionLabel"], "passedBy": CD["passedBy"], "passedByLong": CD["passedByLong"],
    "einzelplanNames": CD["names"], "einzelplanLatest": CD["latestName"], "families": CD["families"],
    "kapitelNames": kap_names, "titelgruppeNames": tg_names,
    "hauptgruppen": hauptgruppen, "hauptfunktionen": hauptfunktionen,
    "fields": ["einzelplan", "kapitel", "gruppe", "zaehlnummer", "titelgruppe", "kind", "name", "values", "funktion"],
    "titel": titel,
}
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(f"wrote {os.path.relpath(OUT)}: {len(titel)} Titel, {os.path.getsize(OUT)/1e6:.1f} MB; checks passed", file=sys.stderr)
