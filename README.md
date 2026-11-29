# NRW Landeshaushalt – Daten und Explorer

## Goal

One simple website that lets a member of the Landtag NRW, a journalist or a citizen become an expert
on the NRW state budget: look up any sum in the budget in full detail, see what it is made of, and see
how it got there over time. Concretely:

- **Drill down on click**: Gesamthaushalt → Einzelplan → Kapitel → Titel, and the same selection sliced
  by Gruppe (economic kind) and Funktion (purpose). Both revenue and expenditure.
- **History as context**: every sum at two chosen years and the change between them, and for a single
  Titel the trail Plan → Nachtrag → Ist across editions.
- **Later, maybe**: other Bundesländer beside NRW for comparison. Not before the NRW part is useful.

Working discipline: the goal is deliberately large, so each session builds the **smallest next step
that is useful on its own**, verifies it, and stops. No one-shot build, no infrastructure before the
step that needs it. The design playbook is `GBD_TAKEAWAYS.md`, distilled from an earlier explorer of
the Global Burden of Disease data built with the same intent.

## Where we are (as of November 2026)

Foundation only: every official budget edition 2002–2027 archived as PDF and XLS, one combined CSV
of all Rohdaten 2013–2027, and a first chart of expenditure per Einzelplan with a government timeline
and year-over-year change. No drill-down, no revenue view, no name tables yet.

## Layout

| Path | Content |
|---|---|
| `data/haushaltsplan/<edition>/` | One directory per edition (`2013`, `2015_Nachtrag_2`, `2027_Entwurf`): official full PDF (2012 on), Rohdaten `.xls` plus an `.xlsx` copy (2013 on), per-Kapitel PDFs and a locally merged `*_zusammengefuegt.pdf` where no official full PDF exists |
| `data/haushaltsplan/manifest.json`, `urls.txt` | Every file URL found on the portal, output of the crawler |
| `data/code_lists/` | `kapitel_names.csv`: Kapitel names per year 2013–2027 from the portal, with PDF-bookmark and nearest-year fallbacks and a `source` column; `kapitel_names_overrides.csv`: hand-checked names for the rest |
| `data/haushaltsplan_rohdaten_2013-2027.csv` | All 30 Rohdaten sheets stacked, zero-padded codes, one row per edition and Titel |
| `PLAN_v02.md` | Proposal for the drill-down explorer, with open questions |
| `GBD_TAKEAWAYS.md` | Design playbook: structure and principles of the earlier GBD explorer mapped onto the budget data |
| `scripts/` | `crawl.py`, `download.py`, `merge_chapters.py`, `combine_rohdaten.py`, `scrape_kapitel_names.py`, `build_chart.py` with its inputs `chart_template.html`, `chart_data.json`, `palette_final.json` |
| `docs/` | GitHub Pages root. `index.html` is the landing page listing versions; `v01.html` is the generated chart page: spending per Einzelplan and year, government timeline, year-over-year change. Published copy: https://claude.ai/artifact/FgKBvki6B4sbafex7YBYoA |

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
python3 scripts/scrape_kapitel_names.py                            # -> data/code_lists/kapitel_names.csv
python3 scripts/build_chart.py scripts/chart_data.json scripts/palette_final.json docs/v01.html
```

Publishing: `docs/` is laid out for GitHub Pages. In the repository settings choose Pages → Deploy from a
branch → `main` and folder `/docs`; `docs/.nojekyll` keeps GitHub from preprocessing the page.

## Key concepts

- Hierarchy: Gesamthaushalt → Einzelplan (ministry, 2 digits) → Kapitel (3) → Titel. A Titel is `Gruppe` (3-digit
  economic kind: below 400 revenue, 400 and above expenditure) plus `Zählnummer` (2). Zählnummer 60–99 means the title
  belongs to the Titelgruppe of that number. `Funktion` (3 digits) classifies purpose across the tree.
- Every edition is a complete snapshot. A Nachtrag restates all titles; it is not a diff. `letzte_fassung = 1` in the
  CSV marks the last edition of each year, which the chart uses.
- CSV columns: `edition, jahr, nachtrag, fassung, letzte_fassung, einzelplan, kapitel, gruppe, zaehlnummer, funktion,
  titel, titelgruppe, ansatz_jahr, ansatz_vorjahr, ist_vorvorjahr, verpflichtungsermaechtigung, zweckbestimmung`.
  Codes are zero-padded strings; load them as text or the leading zeros vanish.
- Names: the Rohdaten have no names except the Titel text. Einzelplan names per year are in `scripts/chart_data.json`,
  Kapitel names per year in `data/code_lists/kapitel_names.csv`; about a third of Kapitel change name over the years.
- Einzelplan numbers are stable, their scope is not: 15 was Gesundheit until 2016 and is Landwirtschaft since 2022;
  09 (Bauen/Verkehr) exists only until 2021; 08 (Heimat, Kommunales, Bau) only from 2017. Names per year are in
  `scripts/chart_data.json`.
- Coverage: structured data only from 2013, a single full PDF from 2012, per-Kapitel PDFs only for 2002–2011.
  `2004` holds the Doppelhaushalt 2004/2005.
- Politics: SPD/Grüne until June 2017, CDU/FDP until June 2022, CDU/Grüne since. The post-election Nachträge 2017
  and 2022 mostly move money between Einzelpläne (reorganisation), with small net change. The 2020/2021 Corona
  spending ran through a Sondervermögen and does not appear in the title data.

## Decisions

Design principles adopted from the GBD explorer (details and rationale in `GBD_TAKEAWAYS.md`):

- Sums first, ratios last: store additive Euro amounts per Titel and edition; shares, changes and per-capita values
  are computed at display time from sums, never stored or summed.
- A complete basis: edition × Titel, with 0 and a `present` flag where a Titel does not exist, so "disappeared"
  and "zero" stay distinguishable and every sum is comparable.
- Hierarchies are derived columns of one leaf column, each checked n:1; the hierarchies must partition the data.
- Two years side by side as the core interaction; linked tables where a selection filters everything else.
- A static site, no server; one contract file read by both pipeline and page; hard assertions instead of silent fixes.

Choices made so far:

- Downloaded files keep the portal's names, including the uppercase `.PDF` of 2003–2006, for traceability.
- Per-Kapitel PDFs are merged into one bookmarked PDF only where no official full PDF exists.
- The chart shows expenditure (Gruppe ≥ 400) of each year's last edition, coloured by policy family with grey for
  everything that is not a ministry; colour follows the Einzelplan number, never the rank.
- The chart page is generated from `scripts/chart_template.html`; the HTML in `charts/` is never edited by hand.

## Next steps, candidates in rough order

Picked one at a time at the start of a session, never pre-built. Each must be usable on its own.

1. Name tables: Kapitel done (`data/code_lists/`); Gruppe and Funktion names still open. The Rohdaten carry only codes.
2. Basis table edition × Titel with `present` flags and the plausibility checks from the playbook.
3. Explorer v1: linked tables Einzelplan → Kapitel → Titel with Gruppe and Funktion beside them, two years
   and the change, revenue and expenditure, as one static page.
4. Time trail per Titel: Plan, Nachträge, next year's `ansatz_vorjahr`, `ist_vorvorjahr` two years later.
5. Haushaltsrechnungen (actuals) and, much later, other Bundesländer.

## Known gaps (as of November 2026)

- The chart shows expenditure only; revenue exists in the CSV but has no view yet.
- `scripts/chart_data.json` and `scripts/palette_final.json` came from one-off scripts outside the repo. Rebuilding
  them means re-aggregating expenditure per year and Einzelplan from `letzte_fassung` rows and re-reading the
  Einzelplan names from each year's `hp.html`.
- Eight Kapitel PDFs of `2014_Nachtrag_1` are dead links on the portal; its spreadsheet is complete.
- Haushaltsrechnungen (final accounts, 2002–2024) are not archived; same structure under `daten/haushaltsrechnung/`.
- Only the passed plans are archived, so draft-versus-passed comparisons are not possible except for 2027.
- Chart palette: the teal pair (03, 04) is close in the dark theme; 13 and 16 are too small to see as bars.
