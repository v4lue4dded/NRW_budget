# NRW Landeshaushalt – Daten und Explorer

Archive of the official state budgets of North Rhine-Westphalia (*Haushaltspläne des Landes NRW*),
2002 to the 2027 draft, with a combined CSV of all Rohdaten 2013–2027, name tables, and a static
explorer site. As of December 2026 the site has seven pages (see Explorer versions), each a single HTML
file that works without a server.

## Goal

One simple website that lets a member of the Landtag NRW, a journalist or a citizen become an expert
on the NRW state budget: look up any sum, see what it is made of, and see how it got there over time.

- **Drill down on click**: Gesamthaushalt → Einzelplan → Kapitel → Titelgruppe → Titel, revenue and
  expenditure, plus the cross-cuts Hauptgruppe (economic kind) and Hauptfunktion (purpose).
- **History as context**: every sum over the years, and for a single Titel the trail Plan → Nachtrag → Ist.
- **Later, maybe**: other Bundesländer for comparison. Not before the NRW part is useful.

Working discipline: the goal is large, so each session builds the **smallest next step that is useful
on its own**, verifies it, and stops. No one-shot build, no infrastructure before the step that needs it.
The design playbook is `GBD_TAKEAWAYS.md`, distilled from the sibling repo `../GBD`, an earlier explorer
of the Global Burden of Disease data built with the same intent.

## Layout

| Path | Content |
|---|---|
| `data/haushaltsplan/<edition>/` | One directory per edition (`2013`, `2015_Nachtrag_2`, `2027_Entwurf`): official full PDF (2012 on), Rohdaten `.xls` plus `.xlsx` (2013 on), per-Kapitel PDFs and a merged `*_zusammengefuegt.pdf` where no official full PDF exists; `manifest.json` and `urls.txt` list every portal URL |
| `data/haushaltsplan_rohdaten_2013-2027.csv` | All 30 Rohdaten sheets stacked, zero-padded codes, one row per edition and Titel |
| `data/code_lists/` | `kapitel_names.csv` per year with a `source` column, `kapitel_names_overrides.csv` for hand-checked names, `titelgruppe_names.csv` from the 2026 PDF, `hauptgruppen.csv` and `hauptfunktionen.csv` from the plan's overview tables |
| `data/explorer_data.json` | One record per Titel (codes, Funktion, latest name, a value per year, null where absent) plus all name tables; built from the CSV, inlined into the explorer pages |
| `scripts/` | Crawler, downloader, PDF merger, CSV combiner, name scrapers, `build_explorer_data.py`, `build_pages.py`, `templates/v02..v07.html` (the explorer sources), `vendor/` (crossfilter2 with its licence), `build_chart.py` with its inputs for v01 |
| `docs/` | GitHub Pages root, all generated: `index.html` lists the versions, `v01.html` to `v07.html` are self-contained pages. Live at https://v4lue4dded.github.io/NRW_budget/ |
| `GBD_TAKEAWAYS.md` | Design playbook, distilled from the sibling GBD explorer |

## Getting started

Sources: the ministry's portal https://www.haushalt.fm.nrw.de/ (plans and Haushaltsrechnungen since 2002);
open data at https://open.nrw/dataset/nrw__haushaltsplan__1572506725 with direct XLS/PDF links for 2013 on,
JSON via `https://ckan.open.nrw.de/api/3/action/package_show?id=nrw__haushaltsplan__1572506725`. Licence:
amtliches Werk, free of copyright (§5 UrhG). Parliamentary documents: https://www.landtag.nrw.de/.

Portal structure, needed only when re-crawling (index of editions: `daten/html/hhp.html`):

```
https://www.haushalt.fm.nrw.de/daten/hh<YEAR>.ges/          regular plan      (hh<YEAR>_<N>.ges = N-th Nachtrag)
  daten/html/hp.html            table of contents; hp_hg.html = Haushaltsgesetz, hp_01.html … hp_20.html = one page per Einzelplan
  daten/pdf/<YEAR>/hh01/*.pdf   one PDF per Kapitel (kap010 = Kapitel 010, kapB10 = Beilage, kap000 = cover)
  daten/pdf/<YEAR>/*Gesamt*.pdf one PDF for the whole plan (2012 on);  *Rohdaten*.xls the whole plan as a sheet (2013 on)
```

Rebuild everything (Python 3 standard library; `pypdf` for PDFs; LibreOffice for `.xlsx`):

```bash
python3 scripts/crawl.py                                           # -> data/haushaltsplan/manifest.json
python3 scripts/download.py core data/haushaltsplan                # Rohdaten XLS + full PDFs, ~320 MB, resumable
python3 scripts/download.py rest_nogesamt data/haushaltsplan       # per-Kapitel PDFs where no full PDF exists (rest = all, ~1.5 GB)
python3 scripts/merge_chapters.py data/haushaltsplan/2002          # one bookmarked PDF from the Kapitel PDFs
for f in data/haushaltsplan/*/*.xls; do soffice --headless --convert-to xlsx --outdir "$(dirname "$f")" "$f"; done
python3 scripts/combine_rohdaten.py                                # -> data/haushaltsplan_rohdaten_2013-2027.csv
python3 scripts/scrape_kapitel_names.py                            # -> data/code_lists/kapitel_names.csv
python3 scripts/extract_titelgruppe_names.py data/haushaltsplan/2026/HHP-2026-Gesamtdokument.pdf 2026
python3 scripts/build_explorer_data.py                             # -> data/explorer_data.json, checked against the CSV totals
python3 scripts/build_pages.py                                     # -> docs/v02.html to v07.html, data and crossfilter inlined
python3 scripts/build_chart.py scripts/chart_data.json scripts/palette_final.json docs/v01.html
```

Every page in `docs/` is one self-contained file: open it from disk, attach it to an e-mail or send it
through a messenger. GitHub Pages serves `docs/` from `main` at https://v4lue4dded.github.io/NRW_budget/ after
each push; `docs/.nojekyll` keeps GitHub from preprocessing the pages.

## Key concepts

- Organisational hierarchy: Gesamthaushalt → Einzelplan (ministry, 2 digits) → Kapitel (3) → Titel. A Titel is
  `Gruppe` (3 digits) plus `Zählnummer` (2). Zählnummer 60–99 puts the title in the Titelgruppe of that number, a
  purpose bracket local to its Kapitel; 45 % of titles are in one, the rest form the bucket "Titel ohne Titelgruppe"
  (key `ohne`). Sizes: 17 Einzelpläne, 2 to 65 Kapitel each (06 holds every university), a median of 21 and up to
  333 Titel per Kapitel.
- Economic classification, a cross-cut valid everywhere: Gruppe below 400 is revenue, 400 and above expenditure;
  the first digit is the Hauptgruppe (4 personnel, 5 operating costs and interest, 6 transfers, 7 construction,
  8 other investment, 9 special financing). `Funktion` (3 digits) classifies purpose the same way; its first digit
  is the Hauptfunktion.
- Every edition is a complete snapshot. A Nachtrag restates all titles; it is not a diff. `letzte_fassung = 1` in
  the CSV marks the last edition of each year, which all pages use.
- CSV columns: `edition, jahr, nachtrag, fassung, letzte_fassung, einzelplan, kapitel, gruppe, zaehlnummer, funktion,
  titel, titelgruppe, ansatz_jahr, ansatz_vorjahr, ist_vorvorjahr, verpflichtungsermaechtigung, zweckbestimmung`.
  Codes are zero-padded strings; load them as text or the leading zeros vanish.
- Names: the Rohdaten carry only codes and the Titel text. Einzelplan names per year are in `scripts/chart_data.json`,
  Kapitel names per year in `data/code_lists/`; about a third of Kapitel change name over the years.
- Einzelplan numbers are stable, their scope is not: 15 was Gesundheit until 2016 and is Landwirtschaft since 2022;
  09 (Bauen/Verkehr) exists only until 2021; 08 (Heimat, Kommunales, Bau) only from 2017. Kapitel move with the
  reorganisations of 2017 and 2022 and may get a new number on the way (Förderung des Wohnungsbaus: 09 050 until
  2016, 08 050 in 2017, part of 08 400 Wohnen since 2018), so a trail is found by name, not by number.
- Coverage: structured data only from 2013, a single full PDF from 2012, per-Kapitel PDFs only for 2002–2011.
  `2004` holds the Doppelhaushalt 2004/2005.
- Politics: SPD/Grüne until June 2017, CDU/FDP until June 2022, CDU/Grüne since. The post-election Nachträge 2017
  and 2022 mostly move money between Einzelplänen, with small net change. Corona spending 2020/2021 ran through a
  Sondervermögen and is invisible in the title data.

## Explorer versions

Each version is a copy of the previous template with one idea changed; all stay reachable from `docs/index.html`.

| Page | What it adds |
|---|---|
| v01 | Expenditure per Einzelplan 2013–2027: stacked bars per year, change vs. previous year, government timeline, edition and coalition under each year |
| v02 | Drill-down Gesamthaushalt → Einzelplan → Kapitel → Titelgruppe → Titel, revenue and expenditure, path in the URL hash |
| v03 | Same with all levels on the page at once; a selection filters the levels below |
| v04 | v03's page on crossfilter: every view is a filter, clicks toggle, selections combine, every view shows what the others leave; Hauptgruppe and Hauptfunktion views added |
| v05 | Search over every category (subsequence matching); change charts behind a per-section toggle, closed by default |
| v06 | Strict search grammar `[Typwort] [Nummer] [Name]`, hits grouped by type, years with data per hit, clickable examples on an empty field |
| v07 | Colour system: Kapitel, Titelgruppen and Titel only in shades of their Einzelplan's colour, no grey tail; Hauptgruppen and Hauptfunktionen on their own categorical palette |

## Decisions

Design principles from the GBD explorer (rationale in `GBD_TAKEAWAYS.md`): sums first, ratios computed at display
time from sums; a complete basis where an absent Titel is distinguishable from zero; hierarchies as n:1 derived
columns of one leaf column that partition the data; linked views as the core interaction; a static site, one
contract read by pipeline and page, hard assertions instead of silent fixes.

- Downloaded files keep the portal's names, including the uppercase `.PDF` of 2003–2006, for traceability.
- Per-Kapitel PDFs are merged into one bookmarked PDF only where no official full PDF exists.
- Colour follows the code, never the rank, wherever a reader can learn it: Einzelpläne by policy family with grey
  for non-ministries. Up to v06 lower levels and Querschnitte used one categorical palette by size or digit. From v07
  every drawn Kapitel, Titelgruppe and Titel wears a shade of its Einzelplan's colour, fixed per category by its rank
  within the Einzelplan (twelve steps alternating lighter and darker so stacked neighbours differ, then a desaturated
  second round); the sub-pixel rest is folded per Einzelplan in a muted shade, so no grey remains below Ebene 1. The
  Querschnitte use their own nine-colour categorical palette (the dataviz reference palette plus a validated teal),
  by code, Hauptfunktionen forwards and Hauptgruppen backwards so the two views do not look alike; HF 9, which has
  no name, stays grey.
- Tail rule for long levels: the twelve largest categories get colours, every further category that reaches 0.1 %
  of a bar in some year is its own grey segment, only the sub-pixel rest is folded into "Übrige"; tables list all.
- Every amount in Mio. €, every selection in the URL hash, every page self-contained with the data inlined
  (about 3.5 MB), so a view can be shared as a link or as a file. No server, no external script.
- Crossfilter semantics from v04 on: one record per Titel and year, one dimension per view, group values are per-year
  sums plus record counts so "absent" stays distinct from 0. Within a view "any of", across views "all of", a view
  never filters itself. Years are the x axis everywhere, never a filter. Einnahmen/Ausgaben is a one-value
  dimension; switching it drops Hauptgruppe, Titelgruppe and Titel selections, which belong to one side.
- Search from v06 on, strict on purpose: the type word is the singular view name as the first word, any
  capitalisation, no plurals or short forms; the number is matched against the code digits from the start with
  `*` or `?` for exactly one digit, never "anything", because the position of a digit carries meaning; the rest is a
  subsequence match as in PyCharm's Search Everywhere. Ranking prefers word starts, contiguous runs, a tight window,
  short labels and coarse levels; ties go to the coarser level, Hauptfunktion first. The list says back what it
  understood, stays open after a pick, tints selected hits, shows each hit's years with data, and leaves out
  categories of the other side of the budget.
- Change charts are closed by default; first-time readers found them intimidating.

## Next steps, candidates in rough order

Picked one at a time at the start of a session, never pre-built. Each must be usable on its own.

1. Gruppe and Funktion names at the 3-digit level (Hauptgruppen and Hauptfunktionen are done).
2. Two-year comparison: pick year A and B, every table shows A → B and the change.
3. Gruppe and Funktion as full slicings of the same selection, beside the organisational path.
4. Time trail per Titel: Plan, Nachträge, next year's `ansatz_vorjahr`, `ist_vorvorjahr` two years later.
5. Haushaltsrechnungen (actuals) and, much later, other Bundesländer.

Extending the data back in time, shelved in November 2026 until asked for. Structured Titel-level data before
2013 does not exist publicly; what exists without parsing is the restated previous-year columns of the 2013
sheet (Ansatz 2012, Ist 2011), the Haushaltsrechnung spreadsheets 2012–2024 (Soll and Ist per Titel, same
portal, columns unverified) and the coarse Destatis/IT.NRW Länder statistics. Before that the per-Kapitel
PDFs 2002–2011 are text, one regular line per Titel (`GGG ZZ FFF Zweckbestimmung … Ansatz Y, Ansatz Y-1,
Differenz, Ist Y-2`, `—` for empty) with printed Titelgruppe, Kapitel and Einzelplan sums to assert against.
Recommended order: `ist_vorvorjahr` and `ansatz_vorjahr` as a second measure (no parsing); the
Haushaltsrechnung sheets; Einzelplan-level 2002–2011 from the one-page overviews; Titel-level parsing of the
Kapitel PDFs only if the old years prove wanted. Caveats: pre-2013 Nachträge print only the amended Kapitel,
and Einzelplan and Kapitel numbering also changed in 2005 and 2010. Open: how far back matters, and
whether Ist is wanted as well as Ansatz.

## Known gaps (as of December 2026)

- 26 Titel carry a Funktion starting with 9, which has no Hauptfunktion name; the pages list them as HF 9 ohne Bezeichnung.
- Titelgruppe names come from the 2026 PDF only; 7 % of Titelgruppen with 2026 data have none, and a number reused
  for another purpose in an earlier year shows the 2026 name.
- `scripts/chart_data.json` and `scripts/palette_final.json` came from one-off scripts outside the repo; rebuilding
  them means re-aggregating expenditure per year and Einzelplan and re-reading Einzelplan names from `hp.html`.
- Eight Kapitel PDFs of `2014_Nachtrag_1` are dead links on the portal; its spreadsheet is complete.
- Haushaltsrechnungen (final accounts, 2002–2024) are not archived; same portal structure under `daten/haushaltsrechnung/`.
- Only passed plans are archived, so draft-versus-passed comparisons are not possible except for 2027.
- v01 palette: the teal pair (03, 04) is close in the dark theme; 13 and 16 are too small to see as bars.
