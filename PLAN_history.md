# Plan: extending the data back in time

Status: proposal, 2026-11-29. Facts below were checked against the portal and the archived files.

## What exists, by source

| Source | Years | Granularity | Form | In repo |
|---|---|---|---|---|
| Portal Rohdaten XLS of the plans | 2013–2027 | Titel, Ansatz | spreadsheet | yes, combined CSV |
| Columns `ansatz_vorjahr`, `ist_vorvorjahr` inside those sheets | Ansatz 2012; Ist 2011–2025 | Titel, restated in the later year's structure | spreadsheet | yes, in the CSV, unused |
| Portal Rohdaten XLS of the Haushaltsrechnungen (actuals) | 2012–2024 | Titel, Soll and Ist | spreadsheet | no |
| Portal Gesamtdokument PDF | 2012 | Titel | text PDF | yes |
| Portal per-Kapitel PDFs | 2002–2011 and their Nachträge | Titel | text PDF, one line per Titel | yes |
| Gesamtplan overviews in the same PDFs (`hg/uebers`, `grupp`, `funkt` in 2002 naming) | 2002–2011 | Einzelplan totals; Gruppe totals; Funktion totals | text PDF, one to three pages | yes |
| Portal Haushaltsrechnung PDFs | 2002–2011 | Titel, Ist | PDF, presumably text | no |
| Landtag Drucksachen, Haushaltsgesetzentwürfe | 1947 on | Titel | scans and PDFs | no |
| Destatis GENESIS and IT.NRW Landesdatenbank, Rechnungsergebnisse and Haushaltsansätze der Länder | about 1990 on | Aufgabenbereich × Gruppierung per Land, no Titel | tables, API | no |

## The answer in short

Structured Titel-level data before 2013 does not exist publicly. Three structured things do exist and
cost no parsing: the restated previous-year columns in the 2013 sheet (Ansatz 2012 and Ist 2011 per
Titel), the Haushaltsrechnung spreadsheets 2012–2024 (actuals per Titel), and the aggregated federal
and state statistics, which are coarse but comparable across Länder. Everything else before 2013
means parsing PDFs. That is feasible: the 2002–2011 PDFs are text, not scans, and every year prints
each Titel as one regular line

```
422 01 011 Bezüge und Nebenleistungen der Beamtinnen und Be-     (wrapped name continues on the next line)
amten . . . . . . . . . . . . . . .   2 412 812   2 300 000   +112 812   2 250 311
GGG ZZ FFF Zweckbestimmung             Ansatz Y    Ansatz Y-1  Differenz  Ist Y-2
```

with `—` or `--` for empty cells, and prints sums for every Titelgruppe, Kapitel and Einzelplan that a
parser can assert against.

## Iterations, each usable on its own

1. **Zero-parsing extension.** Put `ist_vorvorjahr` (Ist 2011–2025) and the 2013 sheet's Ansatz 2012
   into the v02 data file as a second measure next to Ansatz, with a measure switch in the page. Gives
   Plan-versus-Ist per Titel at once. Caveat to show in the page: these values are restated in the
   structure of the later year.
2. **Haushaltsrechnung spreadsheets 2012–2024.** Download the 13 files, check their columns, combine
   them like the plans into `data/haushaltsrechnung_rohdaten_2012-2024.csv`. Actuals per Titel with
   Soll, Ist and the differences, as the ministry reports them. This is the proper source for the
   Plan → Nachtrag → Ist trail (README next step 4).
3. **Einzelplan-level history 2002–2011.** Parse the one-page Haushaltsübersicht of each year (revenue
   and expenditure per Einzelplan, current and previous year) and the Gruppierungs- and
   Funktionenübersicht. Ten more years of bars at level 1 of v02 and in v01, validated against the
   printed totals, with a small parser.
4. **Titel-level 2002–2011 from the Kapitel PDFs.** Parser over the text of all Kapitel PDFs: join
   wrapped names until the numeric tail appears, map `—` to null, read the four amounts, assert every
   printed Titelgruppe, Kapitel and Einzelplan sum, and the overview totals from iteration 3. Store in
   the plan CSV schema with a `quelle` column (`xls` or `pdf`). Start with a sample of 2002, 2006 and
   2010 to confirm one grammar covers all years; `pdfplumber` with column positions is the fallback if
   plain text extraction proves ambiguous.
5. **Haushaltsrechnung PDFs 2002–2011**, same parser family, if actuals are wanted that far back.
6. **Before 2002**: Landtag archive scans, OCR, a different kind of project. Only on request.
7. **Cross-Land context** from Destatis and IT.NRW tables, when other Bundesländer come into scope.

## Risks and things to settle first

- Nachträge 2002–2011 are PDFs that print only the amended Kapitel, unlike the 2013+ spreadsheets,
  which restate everything. A "final edition" per year then means overlaying parsed Nachträge on the
  parsed plan; decide whether the regular plan alone is enough for the old years.
- Einzelplan and Kapitel numbering changed with reorganisations before 2013 too (2005, 2010). The
  per-year Einzelplan lists are already crawled; the Kapitel name scraper takes a year range and should
  be run back to 2002.
- Column meanings of the Haushaltsrechnung sheets are unverified until downloaded.
- Parsing effort: iteration 3 is a session, iteration 4 two to three sessions including validation.

## Open questions

1. How far back matters: 2002, where the portal starts, or earlier, which means scans and OCR?
2. Ansatz only, or also Ist? Ist is cheap for 2012 on (iteration 2) and parseable before that (5).
3. Which first: the zero-parsing extension (1), the actuals spreadsheets (2), or the Einzelplan-level
   history (3)? Recommendation: 1, then 2, then 3; Titel-level parsing (4) only once 3 shows the
   old years are wanted in daily use.
