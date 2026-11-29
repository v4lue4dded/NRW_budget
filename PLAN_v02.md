# Plan: v02 drill-down explorer

Status: built 2026-11-29 (`docs/v02.html`, `scripts/build_v02_data.py`). Kept as the record of the design and decisions.

## What v02 is

One static page `docs/v02.html` with the visual language of `docs/v01.html`. The page is a column
of **level sections** that all have the same structure: stacked bars per year 2013–2027 with the
year's total on the cap, a change-versus-previous-year chart, and a legend table of the categories.
Section 0 shows the Einzelpläne, exactly as v01. Clicking a category appends the next, deeper
section below, filtered to that category, and scrolls to it. Clicking at a higher level replaces
everything below it. The path is in the URL hash so a view can be shared.

## Levels, with counts from the 2026 edition

| Level | Categories under one parent | Form |
|---|---|---|
| Einzelplan | 17 | as v01, policy-family colours |
| Kapitel | 2 to 65 (Einzelplan 06 holds every university) | stacked bars of the largest N plus one grey "Übrige" segment; the legend table lists all, each clickable |
| Titelgruppe (Zählnummer 60–99) plus one bucket "Titel ohne Titelgruppe" | small; 45 % of titles sit in a Titelgruppe | stacked bars; section skipped when the Kapitel has no Titelgruppe, since it would repeat the parent |
| Titel | median 21, up to 333 per Kapitel | a table: code, Zweckbestimmung, amount per year as inline bars; clicking a row shows the Titel's time series |

Every section sums exactly to the clicked segment of the section above; the page asserts this.

## Page structure

- Sticky header: breadcrumb `Gesamt › 05 Schule › 05 310 Grundschulen › Titelgruppe 60`,
  Einnahmen/Ausgaben toggle (question 3), nothing else.
- Government timeline once, under section 0.
- Each section: heading with the parent's name and the parent's amount, the two charts, the legend
  table (code, name of the latest year, amount in the latest year, share, change, click to drill).
- Tooltips as in v01, with the category's name in that year, since Kapitel names change too.
- Categories absent in a year show as 0 (complete basis), never as a missing bar.

## Data

- `scripts/build_v02_data.py` writes `docs/data/v02.json`: for the last edition of each year, one
  record per Titel key with 15 amounts, flagged revenue or expenditure, plus name tables. Roughly
  17,400 keys, 2 to 3 MB uncompressed. The page sums upward on the fly; no server.
- Name tables, new: Kapitel names per year scraped from the portal's `hp_XX.html` pages into
  `data/code_lists/kapitel_names.csv` (this is README next step 1); Titelgruppe names from the
  Gesamtdokument PDFs where extractable, otherwise "Titelgruppe NN"; Titel names = latest `zweckbestimmung`.
- Checks in the build: children sum to parent at every level and year; level-0 totals equal v01.

## Iterations, each usable on its own

1. Kapitel name table, scraped and versioned.
2. Data file plus the page with sections Einzelplan → Kapitel, reusing v01's chart code refactored
   into one "render level section" function.
3. Titelgruppe and Titel sections, with Titelgruppe names from the PDFs where extractable.
4. URL hash deep links, Einnahmen toggle, polish.

## Out of scope for v02

Gruppe, Hauptgruppe and Funktion as alternative drill paths, a two-year comparison selector, the
Plan → Nachtrag → Ist trail per Titel, Haushaltsrechnungen, other Länder.

## Decisions (2026-11-29)

- Levels: every level of the hierarchy as defined, Einzelplan → Kapitel → Titelgruppe → Titel; no
  Hauptgruppe step.
- Crowded sections: stacked bars of the largest categories plus "Übrige", full table beside.
- Einnahmen/Ausgaben toggle in iteration 4; the data file carries both from the start.
- Change chart in every section; timeline once.
- Pages-only loading from a separate JSON file.
- Titel level shows amount per year and Zweckbestimmung; Ist and Verpflichtungsermächtigung later.
- Kapitel names are fetched from the portal.
