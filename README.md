# NRW Landeshaushalt – Haushaltspläne 2002 bis 2027

This repository collects the official budgets of the state of North Rhine-Westphalia
(the *Haushaltspläne des Landes Nordrhein-Westfalen*) as passed by the Landtag,
for every year that the Finanzministerium NRW has published online: **2002 through the
2027 draft**, including every supplementary budget (*Nachtragshaushalt*).

* `data/haushaltsplan/<edition>/` – the downloaded files, one directory per edition
* `data/haushaltsplan/manifest.json`, `urls.txt` – every file URL found on the portal
* `data/haushaltsplan_rohdaten_2013-2027.csv` – all Rohdaten spreadsheets stacked into one CSV with zero-padded codes (section 7)
* `scripts/` – the crawler, downloader, PDF merger and CSV combiner used to build this archive
* This README explains where the files come from and how to fetch them yourself.

> "Landtags-Budget" can mean two things. The *Landeshaushalt* is the whole state budget
> that the Landtag passes each year as the *Haushaltsgesetz*. The Landtag's own
> budget (parliament administration, members, fractions) is **Einzelplan 01 – Landtag**
> inside it. Both are covered here: the full plan is downloaded, and Einzelplan 01 is
> the `hh01/` folder (older editions) or the first section of the Gesamtdokument /
> the rows with `Einzelplan = 1` in the Rohdaten spreadsheet.

## 1. Where the budgets are published

| Source | URL | What you get |
|---|---|---|
| Haushaltsportal of the Ministerium der Finanzen NRW (primary source) | https://www.haushalt.fm.nrw.de/ | Every Haushaltsplan since 2002, Nachträge, the current draft, Haushaltsrechnungen (final accounts) since 2002, graphical analysis |
| Open.NRW open data portal (CKAN record maintained by the Finanzministerium) | https://open.nrw/dataset/nrw__haushaltsplan__1572506725 | The same XLS/PDF files for 2013 onward as a machine-readable dataset |
| Open.NRW CKAN API | https://ckan.open.nrw.de/api/3/action/package_show?id=nrw__haushaltsplan__1572506725 | JSON list of direct download URLs |
| Finanzministerium explanatory pages | https://www.finanzverwaltung.nrw.de/der-haushaltsplan | How the plan is structured, Finanzplanung, Landeshaushaltsordnung |
| Landtag NRW parliamentary documents | https://www.landtag.nrw.de/portal/WWW/dokumentenarchiv/Dokument/ (search for "Haushaltsgesetz") | The government's bill (Drucksache), committee reports and the passed law |

**Licence.** Open.NRW lists the dataset as *Amtliches Werk, lizenzfrei nach §5 Abs. 1 UrhG*
(official work, free of copyright). Contact given there: Ministerium der Finanzen des
Landes NRW, poststelle@fm.nrw.de.

## 2. How the portal is organised

The portal is a plain static site. Every edition lives under a fixed path:

```
https://www.haushalt.fm.nrw.de/daten/hh<YEAR>.ges/        regular Haushaltsplan
https://www.haushalt.fm.nrw.de/daten/hh<YEAR>_<N>.ges/    N-th Nachtragshaushalt of that year
```

Index of all editions: https://www.haushalt.fm.nrw.de/daten/html/hhp.html
Index of all Haushaltsrechnungen (final accounts, 2002–2024): https://www.haushalt.fm.nrw.de/daten/html/hhr.html

Inside an edition:

```
daten/html/hp.html          table of contents (links to the files below)
daten/html/hp_hg.html       Haushaltsgesetz + Gesamtplan (overviews, Gruppierung, Funktionen, Kreditfinanzierungsplan, personnel)
daten/html/hp_01.html ...   one page per Einzelplan (01 Landtag, 02 Ministerpräsident, ..., 20 Allgemeine Finanzverwaltung)
daten/pdf/<YEAR>/hg/*.pdf   PDFs of the Haushaltsgesetz section
daten/pdf/<YEAR>/hh01/*.pdf PDFs of Einzelplan 01, one per Kapitel (kap010.pdf = Kapitel 01 010, kapB10.pdf = Beilage, kap000.pdf = cover + Vorwort)
daten/pdf/<YEAR>/*Gesamtdokument*.pdf   one PDF with the whole plan (2012 onward only)
daten/pdf/<YEAR>/*Rohdaten*.xls         the whole plan as one spreadsheet (2013 onward only)
```

File names vary slightly between years (`Haushaltsplan_2023_Rohdaten.xls`,
`HHP-2019R-Rohdaten.xls`, `gesamt_2021.pdf`, `HHP-2024-Gesamtdokument.pdf`, …), which is
why the crawler in `scripts/crawl.py` reads the HTML pages instead of guessing names.

Editions that exist on the portal (as of November 2026):

| Years | Regular plan | Nachträge available | Gesamtdokument PDF | Rohdaten XLS |
|---|---|---|---|---|
| 2002 | yes | – | no (per-Kapitel PDFs only) | no |
| 2003 | yes | 1 | no | no |
| 2004/2005 | one double budget (directory `hh2004.ges`) | 2004: 2, 2005: 1 | no | no |
| 2006 – 2009 | yes | 2006: 1, 2007: 1, 2008: 2, 2009: 2 | no | no |
| 2010 – 2011 | yes | – | no | no |
| 2012 | yes | – | yes | no |
| 2013 – 2015 | yes | 2013: 1, 2014: 1, 2015: 4 | regular plan only | yes (plan and every Nachtrag) |
| 2016 – 2026 | yes | 2016: 2, 2017: 1, 2018: 1, 2020: 2, 2021: 1, 2022: 1, 2024: 1 | yes (plan and every Nachtrag) | yes (plan and every Nachtrag) |
| 2027 | Haushaltsplanentwurf (government draft, not yet passed) | – | yes | yes |

## 3. The Rohdaten spreadsheet (2013 onward)

One sheet, one row per budget title (*Haushaltsstelle*), 7,000–9,500 rows. Columns:

| Column | Meaning |
|---|---|
| Einzelplan | Section = ministry / constitutional body (1 = Landtag, 2 = Ministerpräsident, 3 = Innen, 4 = Justiz, 5 = Schule, 6 = Wissenschaft/Kultur, 7 = Familie/Integration, 8 = Heimat/Kommunales/Bau, 10 = Umwelt/Verkehr, 11 = Arbeit/Gesundheit/Soziales, 12 = Finanzen, 13 = Landesrechnungshof, 14 = Wirtschaft/Energie, 15 = Landwirtschaft, 16 = Verfassungsgerichtshof, 20 = Allgemeine Finanzverwaltung – names and cuts change with each cabinet) |
| Kapitel | Chapter inside the Einzelplan (e.g. 010 = ministry itself) |
| Gruppe | 3-digit Gruppierungsnummer, the economic kind of revenue/expenditure (0xx–3xx revenue, 4xx–9xx expenditure, 4xx = personnel) |
| Zählnummer | Running number within a Gruppe; 60 to 99 means the title belongs to the Titelgruppe of that number |
| Funktion | 3-digit Funktionskennziffer, the policy purpose |
| Ansatz YYYY in Euro | Budgeted amount for the plan year |
| Ansatz YYYY-1 in Euro | Previous year's budgeted amount |
| Ist YYYY-2 in Euro | Actual result two years earlier |
| Verpflichtungsermächtigung in Euro | Commitment authorisations for future years |
| Zweckbestimmung | Title text |

The files are Excel 97-2003 (`.xls`); an `.xlsx` copy converted with LibreOffice sits next
to each original in this repository.

## 4. How to download everything yourself

### Quick way – the files for 2013 onward via Open.NRW

```bash
curl -s "https://ckan.open.nrw.de/api/3/action/package_show?id=nrw__haushaltsplan__1572506725" \
  | python3 -c 'import json,sys; [print(r["url"]) for r in json.load(sys.stdin)["result"]["resources"]]' \
  | xargs -n1 curl -sO
```

### Complete way – everything from 2002 on (what this repository did)

```bash
# 1. crawl every edition directory on the portal and write manifest.json (~9,300 file links)
python3 scripts/crawl.py

# 2. download the Rohdaten XLS and the Gesamtdokument PDFs (~55 files, ~320 MB)
python3 scripts/download.py core data/haushaltsplan

# 3. download the per-Kapitel PDFs for editions that have no Gesamtdokument (2002–2011 and older Nachträge)
python3 scripts/download.py rest_nogesamt data/haushaltsplan
#    or, for every per-Kapitel PDF of every edition (~9,200 files, ~1.5 GB):
python3 scripts/download.py rest data/haushaltsplan

# 4. stitch the per-Kapitel PDFs of an old edition into one bookmarked PDF (needs: pip install pypdf)
python3 scripts/merge_chapters.py data/haushaltsplan/2002

# 5. optional: .xls -> .xlsx with LibreOffice
for f in data/haushaltsplan/*/*.xls; do soffice --headless --convert-to xlsx --outdir "$(dirname "$f")" "$f"; done
```

The scripts need only Python 3 (standard library); `merge_chapters.py` needs `pypdf`.
`download.py` skips files that are already present, so it can be re-run to resume.

### Manual way

1. Open https://www.haushalt.fm.nrw.de/daten/html/hhp.html and pick the year.
2. On the edition page, "Gesamtdatei … im PDF-Format" is the full plan, "Rohdaten … im
   XLS-Format" the spreadsheet (both only for recent years).
3. For older years click the Einzelplan in the left menu and download the Kapitel PDFs one by one,
   or use the scripts above.

## 5. Related material not included here

* **Haushaltsrechnung** (final accounts, actual revenue and spending) 2002–2024:
  https://www.haushalt.fm.nrw.de/daten/html/hhr.html, same per-Kapitel structure under
  `daten/haushaltsrechnung/hh<YEAR>.ges/`.
* **Finanzplanung** (medium-term financial plan):
  https://www.finanzverwaltung.nrw.de/finanzplanung-des-landes-nordrhein-westfalen
* **Graphical analysis** of each plan from 2013 on: https://www.haushalt.fm.nrw.de/grafik/index.php?year=2026&data_type=1&type=-1
* **Parliamentary process** (Gesetzentwurf, Änderungsanträge, Beschluss): Landtag NRW document archive,
  search for "Haushaltsgesetz <year>" at https://www.landtag.nrw.de/

## 6. Inventory of this repository

Snapshot downloaded on 2026-11-26.

| Directory | Edition | Full-plan PDF | Rohdaten spreadsheet | Kapitel PDFs | Size |
|---|---|---|---|---|---|
| `2002` | Haushaltsplan 2002 | Haushaltsplan_2002_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 333 | 94 MB |
| `2003` | Haushaltsplan 2003 | Haushaltsplan_2003_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 328 | 18 MB |
| `2003_Nachtrag_1` | 1. Nachtragshaushalt 2003 | Haushaltsplan_2003_Nachtrag_1_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 53 | 1 MB |
| `2004` | Doppelhaushalt 2004/2005 | Haushaltsplan_2004_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 322 | 18 MB |
| `2004_Nachtrag_1` | 1. Nachtragshaushalt 2004 | Haushaltsplan_2004_Nachtrag_1_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 68 | 1 MB |
| `2004_Nachtrag_2` | 2. Nachtragshaushalt 2004 | Haushaltsplan_2004_Nachtrag_2_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 18 | 1 MB |
| `2005_Nachtrag_1` | 1. Nachtragshaushalt 2005 | Haushaltsplan_2005_Nachtrag_1_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 158 | 2 MB |
| `2006` | Haushaltsplan 2006 | Haushaltsplan_2006_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 333 | 17 MB |
| `2006_Nachtrag_1` | 1. Nachtragshaushalt 2006 | Haushaltsplan_2006_Nachtrag_1_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 27 | 0 MB |
| `2007` | Haushaltsplan 2007 | Haushaltsplan_2007_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 315 | 15 MB |
| `2007_Nachtrag_1` | 1. Nachtragshaushalt 2007 | Haushaltsplan_2007_Nachtrag_1_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 45 | 1 MB |
| `2008` | Haushaltsplan 2008 | Haushaltsplan_2008_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 337 | 19 MB |
| `2008_Nachtrag_1` | 1. Nachtragshaushalt 2008 | Haushaltsplan_2008_Nachtrag_1_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 71 | 1 MB |
| `2008_Nachtrag_2` | 2. Nachtragshaushalt 2008 | Haushaltsplan_2008_Nachtrag_2_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 35 | 0 MB |
| `2009` | Haushaltsplan 2009 | Haushaltsplan_2009_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 323 | 19 MB |
| `2009_Nachtrag_1` | 1. Nachtragshaushalt 2009 | Haushaltsplan_2009_Nachtrag_1_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 47 | 1 MB |
| `2009_Nachtrag_2` | 2. Nachtragshaushalt 2009 | Haushaltsplan_2009_Nachtrag_2_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 51 | 1 MB |
| `2010` | Haushaltsplan 2010 | Haushaltsplan_2010_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 325 | 15 MB |
| `2011` | Haushaltsplan 2011 | Haushaltsplan_2011_zusammengefuegt.pdf (merged from Kapitel PDFs) | – | 320 | 27 MB |
| `2012` | Haushaltsplan 2012 | Haushaltsplan_gesamt_2012.pdf | – | 0 | 12 MB |
| `2013` | Haushaltsplan 2013 | Haushaltsplan_2013_gesamt.pdf | Haushaltsplan_2013_Rohdaten.xls + .xlsx | 0 | 14 MB |
| `2013_Nachtrag_1` | 1. Nachtragshaushalt 2013 | Haushaltsplan_2013_Nachtrag_1_zusammengefuegt.pdf (merged from Kapitel PDFs) | Nachtragshaushaltsplan_2013_Rohdaten.xls + .xlsx | 38 | 3 MB |
| `2014` | Haushaltsplan 2014 | Haushaltsplan_2014_gesamt.pdf | Haushaltsplan_2014_Rohdaten.xls + .xlsx | 0 | 15 MB |
| `2014_Nachtrag_1` | 1. Nachtragshaushalt 2014 | Haushaltsplan_2014_Nachtrag_1_zusammengefuegt.pdf (merged from Kapitel PDFs) | Haushaltsplan-1-Nachtrag-2014-Rohdaten.xls + .xlsx | 46 | 4 MB |
| `2015` | Haushaltsplan 2015 | Haushaltsplan_2015_gesamt.pdf | Haushaltsplan_2015_Rohdaten.xls + .xlsx | 0 | 17 MB |
| `2015_Nachtrag_1` | 1. Nachtragshaushalt 2015 | Haushaltsplan_2015_Nachtrag_1_zusammengefuegt.pdf (merged from Kapitel PDFs) | Haushaltsplan-1-Nachtrag-2015-Rohdaten.xls + .xlsx | 15 | 3 MB |
| `2015_Nachtrag_2` | 2. Nachtragshaushalt 2015 | Haushaltsplan_2015_Nachtrag_2_zusammengefuegt.pdf (merged from Kapitel PDFs) | Haushaltsplan-2-Nachtrag-2015-Rohdaten.xls + .xlsx | 39 | 4 MB |
| `2015_Nachtrag_3` | 3. Nachtragshaushalt 2015 | Haushaltsplan_2015_Nachtrag_3_zusammengefuegt.pdf (merged from Kapitel PDFs) | Haushaltsplan-3-Nachtrag-2015-Rohdaten.xls + .xlsx | 28 | 3 MB |
| `2015_Nachtrag_4` | 4. Nachtragshaushalt 2015 | Haushaltsplan_2015_Nachtrag_4_zusammengefuegt.pdf (merged from Kapitel PDFs) | Haushaltsplan-4-Nachtrag-2015-Rohdaten.xls + .xlsx | 14 | 3 MB |
| `2016` | Haushaltsplan 2016 | Haushaltsplan_2016_gesamt.pdf | Haushaltsplan_2016_Rohdaten.xls + .xlsx | 0 | 20 MB |
| `2016_Nachtrag_1` | 1. Nachtragshaushalt 2016 | 1_Nachtragshaushaltsplan_2016_gesamt.pdf | Haushaltsplan-1-Nachtrag-2016-Rohdaten.xls + .xlsx | 0 | 2 MB |
| `2016_Nachtrag_2` | 2. Nachtragshaushalt 2016 | HHP_2016N2R-Gesamtdatei.pdf | HHP_2016N2R-Rohdaten-Gesamtdatei.xls + .xlsx | 0 | 2 MB |
| `2017` | Haushaltsplan 2017 | Haushaltsplan_2017_gesamt.pdf | Haushaltsplan_2017_Rohdaten.xls + .xlsx | 0 | 18 MB |
| `2017_Nachtrag_1` | 1. Nachtragshaushalt 2017 | 2017N1R-Gesamtdokument.pdf | 2017N1R-Rohdaten.xls + .xlsx | 0 | 2 MB |
| `2018` | Haushaltsplan 2018 | HHP-2018R-Gesamtdokument.pdf | HHP-2018R-Rohdaten.xls + .xlsx | 0 | 18 MB |
| `2018_Nachtrag_1` | 1. Nachtragshaushalt 2018 | HHP-2018N1R-Gesamtdokument.pdf | HHP-2018N1R-Rohdaten.xls + .xlsx | 0 | 2 MB |
| `2019` | Haushaltsplan 2019 | HHP-2019R-Gesamtdokument.pdf | HHP-2019R-Rohdaten.xls + .xlsx | 0 | 16 MB |
| `2020` | Haushaltsplan 2020 | HHP-2020R-Gesamtdokument.pdf | HHP-2020R-Rohdaten.xls + .xlsx | 0 | 17 MB |
| `2020_Nachtrag_1` | 1. Nachtragshaushalt 2020 | HHP-2020N1R-Gesamtdokument.pdf | HHP-2020N1R-Rohdaten.xls + .xlsx | 0 | 2 MB |
| `2020_Nachtrag_2` | 2. Nachtragshaushalt 2020 | HHP-2020N2R-Gesamtdokument.pdf | HHP-2020N2R-Rohdaten.xls + .xlsx | 0 | 2 MB |
| `2021` | Haushaltsplan 2021 | gesamt_2021.pdf | Haushaltsplan_2021_Rohdaten.xls + .xlsx | 0 | 17 MB |
| `2021_Nachtrag_1` | 1. Nachtragshaushalt 2021 | HHP-2021N1R-Gesamtdokument.pdf | HHP-2021N1R-Rohdaten.xls + .xlsx | 0 | 2 MB |
| `2022` | Haushaltsplan 2022 | gesamt_2022.pdf | Haushaltsplan_2022_Rohdaten.xls + .xlsx | 0 | 18 MB |
| `2022_Nachtrag_1` | 1. Nachtragshaushalt 2022 | HHP-2022N1R-Gesamtdokument.pdf | HHP-2022N1R-Rohdaten.xls + .xlsx | 0 | 3 MB |
| `2023` | Haushaltsplan 2023 | HHP-2023-Gesamtdokument.pdf | Haushaltsplan_2023_Rohdaten.xls + .xlsx | 0 | 20 MB |
| `2024` | Haushaltsplan 2024 | HHP-2024-Gesamtdokument.pdf | Haushaltsplan_2024_Rohdaten.xls + .xlsx | 0 | 21 MB |
| `2024_Nachtrag_1` | 1. Nachtragshaushalt 2024 | HHP-2024N1R-Gesamtdokument.pdf | HHP-2024N1R-Rohdaten.xls + .xlsx | 0 | 3 MB |
| `2025` | Haushaltsplan 2025 | HHP-2025-Gesamtdokument.pdf | Haushaltsplan_2025_Rohdaten.xls + .xlsx | 0 | 21 MB |
| `2026` | Haushaltsplan 2026 | HHP-2026-Gesamtdokument.pdf | Haushaltsplan_2026_Rohdaten.xls + .xlsx | 0 | 33 MB |
| `2027_Entwurf` | Haushaltsplanentwurf 2027 (draft) | HHE-2027-Gesamtdokument.pdf | Haushaltsplanentwurf_2027_Rohdaten.xls + .xlsx | 0 | 24 MB |

Total: 3800 files, 0.59 GB. Per-Kapitel PDFs were downloaded only for editions without an official Gesamtdokument; for those editions `Haushaltsplan_<edition>_zusammengefuegt.pdf` is a locally merged, bookmarked single PDF built with `scripts/merge_chapters.py`. Eight Kapitel PDFs of `2014_Nachtrag_1` are dead links (HTTP 404) on the portal itself; its Rohdaten spreadsheet is complete. File names are kept exactly as on the portal, including the uppercase `.PDF` extension used by the 2003–2006 editions.

## 7. Combined CSV of all Rohdaten (2013–2027)

`data/haushaltsplan_rohdaten_2013-2027.csv` stacks all 30 Rohdaten spreadsheets into one UTF-8,
comma-separated file, built by `scripts/combine_rohdaten.py` (stdlib only, reads the `.xlsx` copies).

Every edition is a **complete snapshot** of the whole budget, not a diff: a Nachtrag repeats all
titles with their amended amounts. For a time series take one edition per year, e.g. the rows with
`letzte_fassung = 1` (the last Nachtrag of each year, the regular plan where there was none, and the
draft for 2027).

| Column | Content |
|---|---|
| `edition` | Directory name of the source, e.g. `2015_Nachtrag_2`, `2027_Entwurf` |
| `jahr` | Plan year |
| `nachtrag` | 0 for the regular plan or draft, otherwise the Nachtrag number |
| `fassung` | `Plan`, `Nachtrag` or `Entwurf` |
| `letzte_fassung` | 1 if this is the latest edition of that year in the archive |
| `einzelplan` | 2-digit zero-padded code, e.g. `01` Landtag |
| `kapitel` | 3-digit zero-padded chapter within the Einzelplan, e.g. `010` |
| `gruppe` | 3-digit zero-padded Gruppierungsnummer, e.g. `071`; below `400` revenue, from `400` expenditure |
| `zaehlnummer` | 2-digit zero-padded running number, e.g. `81` |
| `funktion` | 3-digit zero-padded Funktionskennziffer, e.g. `011` |
| `titel` | `gruppe` + `zaehlnummer`, the 5-digit Titelnummer, e.g. `42281` |
| `titelgruppe` | The Titelgruppe number when the title belongs to one (Zählnummer 60 to 99 carry the Titelgruppe number), otherwise empty |
| `ansatz_jahr` | Budgeted amount for `jahr` in Euro |
| `ansatz_vorjahr` | Budgeted amount for `jahr - 1` in Euro |
| `ist_vorvorjahr` | Actual result for `jahr - 2` in Euro |
| `verpflichtungsermaechtigung` | Commitment authorisation in Euro |
| `zweckbestimmung` | Title text |

A Titel is uniquely identified within one edition by `einzelplan`, `kapitel`, `gruppe`, `zaehlnummer`.
Codes are strings; keep them as text when loading (e.g. `pandas.read_csv(..., dtype={"einzelplan": str, "kapitel": str, "gruppe": str, "zaehlnummer": str, "funktion": str, "titel": str})`)
so the leading zeros survive.
