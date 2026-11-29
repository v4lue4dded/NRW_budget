#!/usr/bin/env python3
"""Merge the per-chapter (Kapitel) PDFs of one budget edition into a single PDF.

The Finanzministerium only publishes a single "Gesamtdokument" PDF from 2012 on.
For 2002-2011 (and most older Nachtragshaushalte) the budget is only available as
~300 small PDFs, one per chapter. This script stitches them together in the order
they appear on the portal: Haushaltsgesetz (hg/) first, then Einzelplan 01 .. 20.

Usage:  python3 scripts/merge_chapters.py data/haushaltsplan/2002 [more edition dirs...]
Requires: pypdf  (pip install pypdf)
"""
import json, os, re, sys
from pypdf import PdfReader, PdfWriter

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(HERE, "..", "data", "haushaltsplan", "manifest.json")

def label(slug):
    y, _, n = slug.partition("_")
    if slug == "2027": return "2027_Entwurf"
    return f"{y}_Nachtrag_{n}" if n else y

def rel_of(url):
    p = re.sub(r"^https?://[^/]+", "", url)
    p = re.sub(r"^/daten/hh[^/]+\.ges/daten/pdf/\d{4}/", "", p)
    return re.sub(r"^/daten/hh[^/]+\.ges/", "", p)

def order_key(rel):
    # hg/ (Haushaltsgesetz + Gesamtplan) first, then hh01, hh02, ... numerically
    d, _, name = rel.partition("/")
    if d == "hg": return (0, 0, 0)
    m = re.match(r"hh(\d+)", d)
    return (1, int(m.group(1)) if m else 99, 0)

def merge(edition_dir):
    edition_dir = os.path.abspath(edition_dir)
    lab = os.path.basename(edition_dir)
    man = json.load(open(MANIFEST))
    slug = next((s for s in man if label(s) == lab), None)
    if slug is None:
        raise SystemExit(f"{lab}: no edition with this name in {MANIFEST} (known: {sorted(label(s) for s in man)})")
    files = [rel_of(f["url"]) for f in man[slug]["files"]
             if f["url"].lower().endswith(".pdf") and not re.search(r"gesamt", f["url"].split("/")[-1], re.I)]
    # manifest order already follows the portal's page order within an Einzelplan; sort stably by section
    files = sorted(files, key=order_key)
    out = os.path.join(edition_dir, f"Haushaltsplan_{lab}_zusammengefuegt.pdf")
    w = PdfWriter()
    missing, pages = [], 0
    for rel in files:
        path = os.path.join(edition_dir, rel)
        if not os.path.exists(path):
            missing.append(rel); continue
        try:
            r = PdfReader(path)
            start = len(w.pages)
            for pg in r.pages: w.add_page(pg)
            w.add_outline_item(rel, start)
            pages += len(r.pages)
        except Exception as e:
            missing.append(f"{rel} (unreadable: {e})")
    with open(out, "wb") as fh: w.write(fh)
    print(f"{lab}: {len(files)-len(missing)} files, {pages} pages -> {os.path.relpath(out)}" + (f"  MISSING: {missing}" if missing else ""), flush=True)

if __name__ == "__main__":
    for d in sys.argv[1:]: merge(d)
