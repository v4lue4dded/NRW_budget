# NRW Landeshaushalt – Daten und Explorer

Archive of the official state budgets of North Rhine-Westphalia (*Haushaltspläne des Landes NRW*),
2002 to the 2027 draft, with a combined CSV of all Rohdaten 2013–2027, name tables, and a static
explorer site. As of December 2026 the site has six pages, each a single HTML file that works without a server:
v01, expenditure per Einzelplan with a government timeline; v02, the drill-down from the whole budget
to the single Titel; v03, the same with every level visible at once; v04, the v03 page on
crossfilter semantics: every view is a filter, selections combine, all other views follow; v05, v04 plus a
fuzzy search over every category and change charts hidden behind a per-section toggle; v06, v05 with a strict
search grammar (type word, code pattern, name), grouped hits, year spans and clickable examples.

## Goal

One simple website that lets a member of the Landtag NRW, a journalist or a citizen become an expert
on the NRW state budget: look up any sum, see what it is made of, and see how it got there over time.

- **Drill down on click**: Gesamthaushalt → Einzelplan → Kapitel → Titelgruppe → Titel, revenue and
  expenditure. Later the same selection sliced by Gruppe (economic kind) and Funktion (purpose).
- **History as context**: every sum at two chosen years and the change between them, and for a single
  Titel the trail Plan → Nachtrag → Ist across editions.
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
| `scripts/` | Crawler, downloader, PDF merger, CSV combiner, name scrapers, `build_explorer_data.py`, `build_pages.py`, `templates/v02..v06.html` (the explorer sources), `vendor/` (crossfilter2 with its licence), and `build_chart.py` with its inputs for v01 |
| `docs/` | GitHub Pages root, all generated: `index.html` lists versions, `v01.html` to `v06.html` are self-contained pages with the data inlined. Published copy of v01: https://claude.ai/artifact/FgKBvki6B4sbafex7YBYoA |
| `GBD_TAKEAWAYS.md`, `PLAN_v02.md`, `PLAN_history.md` | Design playbook; design record of v02; proposal for extending the data back in time |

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
python3 scripts/build_pages.py                                     # -> docs/v02.html to v06.html with the data (v04 to v06: and crossfilter) inlined
python3 scripts/build_chart.py scripts/chart_data.json scripts/palette_final.json docs/v01.html
```

Every page in `docs/` is one self-contained file: open it from disk, attach it to an e-mail or send it
through a messenger. Publishing: in the repository settings choose Pages → Deploy from a branch → `main`, folder `/docs`;
`docs/.nojekyll` keeps GitHub from preprocessing the pages.

## Key concepts

- Organisational hierarchy: Gesamthaushalt → Einzelplan (ministry, 2 digits) → Kapitel (3) → Titel. A Titel is
  `Gruppe` (3 digits) plus `Zählnummer` (2). Zählnummer 60–99 puts the title in the Titelgruppe of that number, a
  purpose bracket local to its Kapitel; 45 % of titles are in one.
- Economic classification, a cross-cut valid everywhere: Gruppe below 400 is revenue, 400 and above expenditure;
  the first digit is the Hauptgruppe (4 personnel, 5 operating costs and interest, 6 transfers, 7 construction,
  8 other investment, 9 special financing). `Funktion` (3 digits) classifies purpose the same way.
- Every edition is a complete snapshot. A Nachtrag restates all titles; it is not a diff. `letzte_fassung = 1` in
  the CSV marks the last edition of each year, which both pages use.
- CSV columns: `edition, jahr, nachtrag, fassung, letzte_fassung, einzelplan, kapitel, gruppe, zaehlnummer, funktion,
  titel, titelgruppe, ansatz_jahr, ansatz_vorjahr, ist_vorvorjahr, verpflichtungsermaechtigung, zweckbestimmung`.
  Codes are zero-padded strings; load them as text or the leading zeros vanish.
- Names: the Rohdaten carry only codes and the Titel text. Einzelplan names per year are in `scripts/chart_data.json`,
  Kapitel names per year in `data/code_lists/`; about a third of Kapitel change name over the years.
- Einzelplan numbers are stable, their scope is not: 15 was Gesundheit until 2016 and is Landwirtschaft since 2022;
  09 (Bauen/Verkehr) exists only until 2021; 08 (Heimat, Kommunales, Bau) only from 2017.
- Coverage: structured data only from 2013, a single full PDF from 2012, per-Kapitel PDFs only for 2002–2011.
  `2004` holds the Doppelhaushalt 2004/2005.
- Politics: SPD/Grüne until June 2017, CDU/FDP until June 2022, CDU/Grüne since. The post-election Nachträge 2017
  and 2022 mostly move money between Einzelpläne, with small net change. Corona spending 2020/2021 ran through a
  Sondervermögen and is invisible in the title data.

## Decisions

Design principles from the GBD explorer (rationale in `GBD_TAKEAWAYS.md`): sums first, ratios computed at display
time from sums; a complete basis where an absent Titel is distinguishable from zero; hierarchies as n:1 derived
columns of one leaf column that partition the data; two years side by side and linked tables as the core
interaction; a static site, one contract read by pipeline and page, hard assertions instead of silent fixes.

Choices made so far:

- Downloaded files keep the portal's names, including the uppercase `.PDF` of 2003–2006, for traceability.
- Per-Kapitel PDFs are merged into one bookmarked PDF only where no official full PDF exists.
- v01 colours Einzelpläne by policy family with grey for everything that is not a ministry; colour follows the
  number, never the rank. Below Einzelplan, v02 colours by size within a section.
- v02 and v03 colour the twelve largest categories, draw every further category that reaches 0.1 % of a
  bar in some year as its own light-grey segment without gaps, and fold only the sub-pixel rest into
  "Übrige"; the table lists all. v02 skips the Titelgruppe level where a Kapitel has none. Both keep the
  path in the URL hash so views can be shared and state every amount in Mio. € so no unit changes between levels.
- v03 keeps all four level sections on the page: unfiltered they show the whole budget split at that level,
  keyed by the full code path, so Kapitel, Titelgruppen and Titel of different parents can sit side by side;
  a selection highlights its own level and filters only the levels below.
- `data/explorer_data.json` holds one record per Titel with a value per year and null where the Titel is absent;
  `build_pages.py` inlines it into every explorer page, about 3.5 MB each, so no page needs a server.
- v04 keeps v03's page as it is (stacked bars per year, government timeline, edition and coalition labels,
  all levels on the page, tail rule, tables) and adds Hauptgruppen and Hauptfunktionen as two cross-cut views.
  Underneath, the path logic is replaced by the crossfilter library: one record per Titel and year, one
  dimension per view, group values are per-year sums plus record counts so "absent" stays distinct from 0.
  A click toggles a category; several in one view combine as "any of", views combine as "all of", and every
  view shows the sums under all other views' selections while its own selection is highlighted and the rest
  dimmed, which is crossfilter's rule. Years stay on the x axis everywhere and are not a filter.
  Einnahmen/Ausgaben is a one-value dimension; switching it drops Hauptgruppe, Titelgruppe and Titel
  selections, which belong to one side of the budget. The selection lives in the URL hash.
- v05 adds to v04 a search box over every category of every view and hides the change charts behind a toggle per
  section, closed by default. Matching is subsequence matching as in PyCharm's Search Everywhere: the query's
  characters must occur in the label in that order, gaps allowed, case and diacritics ignored, spaces in the query
  dropped; ranking prefers hits at word starts, contiguous runs, a tight window, an early start, short labels and
  coarse levels, and ties go to the coarser level in the order Hauptfunktionen, Hauptgruppen, Einzelpläne,
  Kapitel, Titelgruppen, Titel. A chosen hit toggles the category exactly like a click on its bar; the list stays open with selected hits
  tinted, so several hits can be taken in a row, for instance every Kapitel on road building across the
  Ressort changes. Titel, Titelgruppen and
  Hauptgruppen of the other side (Einnahmen vs Ausgaben) are left out of the hits.
- v06 makes the search grammar strict and visible: `[Typwort] [Nummer] [Name]`, each optional, in that order. The
  type word is the singular name of a view as the first word, any capitalisation, no plurals or short forms, so
  that what people read in the list is what they type. The number is matched against the code digits from the
  start, `*` or `?` standing for exactly one digit, never for "anything", because the position of a budget digit
  carries meaning. The first line of the hit list says back what was understood ("nur Kapitel · Nummer **050 ·
  Name: wohn"), hits are grouped by type with clickable headers that insert or remove the type word, every hit
  shows its years with data in the current side of the budget, amber when it misses the latest year, and chips
  say "bis 2017" for the same case. An empty field shows four clickable examples and the page logic; the intro
  shrank to two sentences with a "?" next to the field.
- Explorer versions stay side by side as `docs/vNN.html`; `v01.html` is generated from a template, `v02.html` is source.

## Next steps, candidates in rough order

Picked one at a time at the start of a session, never pre-built. Each must be usable on its own.

1. Gruppe and Funktion names at the 3-digit level (Hauptgruppen and Hauptfunktionen are done).
2. Two-year comparison in v02: pick year A and B, every table shows A → B and the change.
3. Gruppe and Funktion as alternative slicings of the same selection, beside the organisational path.
4. Time trail per Titel: Plan, Nachträge, next year's `ansatz_vorjahr`, `ist_vorvorjahr` two years later.
5. Haushaltsrechnungen (actuals) and, much later, other Bundesländer.

## Known gaps (as of November 2026)

- 26 Titel carry a Funktion starting with 9, which has no Hauptfunktion name; v04 lists them as HF 9 ohne Bezeichnung.
- Titelgruppe names come from the 2026 PDF only; 7 % of Titelgruppen with 2026 data have none, and a number reused
  for another purpose in an earlier year shows the 2026 name.
- `scripts/chart_data.json` and `scripts/palette_final.json` came from one-off scripts outside the repo; rebuilding
  them means re-aggregating expenditure per year and Einzelplan and re-reading Einzelplan names from `hp.html`.
- Eight Kapitel PDFs of `2014_Nachtrag_1` are dead links on the portal; its spreadsheet is complete.
- Haushaltsrechnungen (final accounts, 2002–2024) are not archived; same portal structure under `daten/haushaltsrechnung/`.
- Only passed plans are archived, so draft-versus-passed comparisons are not possible except for 2027.
- v01 palette: the teal pair (03, 04) is close in the dark theme; 13 and 16 are too small to see as bars.
