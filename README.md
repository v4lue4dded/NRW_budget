# NRW Landeshaushalt – Haushaltspläne 2002 bis 2027

Archive of the official state budgets of North Rhine-Westphalia (*Haushaltspläne des Landes NRW*) as
published by the Ministerium der Finanzen: every edition from 2002 to the 2027 draft, including all
supplementary budgets (*Nachträge*), as PDF and XLS/XLSX, plus one combined CSV (2013–2027) and an
interactive chart of spending per ministry. For anyone analysing NRW state spending over time, human
or agent. State as of November 2026: download complete, CSV validated, chart published.

## Layout

| Path | Content |
|---|---|
| `data/haushaltsplan/<edition>/` | One directory per edition (`2013`, `2015_Nachtrag_2`, `2027_Entwurf`): official full PDF (2012 on), Rohdaten `.xls` plus an `.xlsx` copy (2013 on), per-Kapitel PDFs and a locally merged `*_zusammengefuegt.pdf` where no official full PDF exists |
| `data/haushaltsplan/manifest.json`, `urls.txt` | Every file URL found on the portal, output of the crawler |
| `data/haushaltsplan_rohdaten_2013-2027.csv` | All 30 Rohdaten sheets stacked, zero-padded codes, one row per edition and Titel |
| `scripts/` | `crawl.py`, `download.py`, `merge_chapters.py`, `combine_rohdaten.py`, `build_chart.py` with its inputs `chart_template.html`, `chart_data.json`, `palette_final.json` |
| `charts/einzelplan_ausgaben.html` | Generated page: spending per Einzelplan and year, government timeline, year-over-year change. Published copy: https://claude.ai/artifact/FgKBvki6B4sbafex7YBYoA |

## Getting started

Sources. Primary: the ministry's portal https://www.haushalt.fm.nrw.de/ (plans since 2002, Haushaltsrechnungen
since 2002). Open data: https://open.nrw/dataset/nrw__haushaltsplan__1572506725 with direct XLS/PDF links
for 2013 on, JSON via `https://ckan.open.nrw.de/api/3/action/package_show?id=nrw__haushaltsplan__1572506725`.
Licence: amtliches Werk, free of copyright (§5 UrhG). Parliamentary documents: https://www.landtag.nrw.de/.

Portal structure, needed only when re-crawling:

```
https://www.haushalt.fm.nrw.de/daten/hh<YEAR>.ges/          regular plan      (hh<YEAR>_<N>.ges = N-th Nachtrag)
  daten/html/hp.html            table of contents; hp_hg.html = Haushaltsgesetz, hp_01.html … hp_20.html = one page per Einzelplan
  daten/pdf/<YEAR>/hh01/*.pdf   one PDF per Kapitel (kap010 = Kapitel 010, kapB10 = Beilage, kap000 = cover)
  daten/pdf/<YEAR>/*Gesamt*.pdf one PDF for the whole plan (2012 on);  *Rohdaten*.xls the whole plan as a sheet (2013 on)
```
Index of editions: https://www.haushalt.fm.nrw.de/daten/html/hhp.html. File names differ per year, so the
crawler reads the HTML pages instead of guessing.

Rebuild everything (Python 3 standard library; `pypdf` for merging; LibreOffice for `.xlsx`):

```bash
python3 scripts/crawl.py                                           # -> data/haushaltsplan/manifest.json
python3 scripts/download.py core data/haushaltsplan                # Rohdaten XLS + full PDFs, ~320 MB, resumable
python3 scripts/download.py rest_nogesamt data/haushaltsplan       # per-Kapitel PDFs where no full PDF exists (rest = all, ~1.5 GB)
python3 scripts/merge_chapters.py data/haushaltsplan/2002          # one bookmarked PDF from the Kapitel PDFs
for f in data/haushaltsplan/*/*.xls; do soffice --headless --convert-to xlsx --outdir "$(dirname "$f")" "$f"; done
python3 scripts/combine_rohdaten.py                                # -> data/haushaltsplan_rohdaten_2013-2027.csv
python3 scripts/build_chart.py scripts/chart_data.json scripts/palette_final.json charts/einzelplan_ausgaben.html
```

## Key concepts

- Hierarchy: Gesamthaushalt → Einzelplan (ministry, 2 digits) → Kapitel (3) → Titel. A Titel is `Gruppe` (3-digit
  economic kind: below 400 revenue, 400 and above expenditure) plus `Zählnummer` (2). Zählnummer 60–99 means the title
  belongs to the Titelgruppe of that number. `Funktion` (3 digits) classifies purpose across the tree.
- Every edition is a complete snapshot. A Nachtrag restates all titles; it is not a diff. `letzte_fassung = 1` in the
  CSV marks the last edition of each year, which the chart uses.
- CSV columns: `edition, jahr, nachtrag, fassung, letzte_fassung, einzelplan, kapitel, gruppe, zaehlnummer, funktion,
  titel, titelgruppe, ansatz_jahr, ansatz_vorjahr, ist_vorvorjahr, verpflichtungsermaechtigung, zweckbestimmung`.
  Codes are zero-padded strings; load them as text or the leading zeros vanish.
- Einzelplan numbers are stable, their scope is not: 15 was Gesundheit until 2016 and is Landwirtschaft since 2022;
  09 (Bauen/Verkehr) exists only until 2021; 08 (Heimat, Kommunales, Bau) only from 2017. Names per year are in
  `scripts/chart_data.json`.
- Coverage: structured data only from 2013, a single full PDF from 2012, per-Kapitel PDFs only for 2002–2011.
  `2004` holds the Doppelhaushalt 2004/2005.
- Politics: SPD/Grüne until June 2017, CDU/FDP until June 2022, CDU/Grüne since. The post-election Nachträge 2017
  and 2022 mostly move money between Einzelpläne (reorganisation), with small net change. The 2020/2021 Corona
  spending ran through a Sondervermögen and does not appear in the title data.

## Decisions

- Downloaded files keep the portal's names, including the uppercase `.PDF` of 2003–2006, for traceability.
- Per-Kapitel PDFs are merged into one bookmarked PDF only where no official full PDF exists.
- The chart shows expenditure (Gruppe ≥ 400) of each year's last edition, coloured by policy family with grey for
  everything that is not a ministry; colour follows the Einzelplan number, never the rank.
- The chart page is generated from `scripts/chart_template.html`; the HTML in `charts/` is never edited by hand.

## Known gaps (as of November 2026)

- `scripts/chart_data.json` and `scripts/palette_final.json` came from one-off scripts outside the repo. Rebuilding
  them means re-aggregating expenditure per year and Einzelplan from `letzte_fassung` rows and re-reading the
  Einzelplan names from each year's `hp.html`.
- Eight Kapitel PDFs of `2014_Nachtrag_1` are dead links on the portal; its spreadsheet is complete.
- Haushaltsrechnungen (final accounts, 2002–2024) are not archived; same structure under `daten/haushaltsrechnung/`.
- Only the passed plans are archived, so draft-versus-passed comparisons are not possible except for 2027.
- Chart palette: the teal pair (03, 04) is close in the dark theme; 13 and 16 are too small to see as bars.
