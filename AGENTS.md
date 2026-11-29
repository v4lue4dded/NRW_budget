# Working in this repo

## Start here
- `README.md`: Goal and Where we are first, then Layout and Key concepts (hierarchy, CSV columns, what an edition is).
- `GBD_TAKEAWAYS.md` before designing any pipeline or page; it is the agreed design playbook.
- `scripts/combine_rohdaten.py` defines the CSV schema; `scripts/chart_template.html` holds all chart logic.

## Commands
- Re-download, resumable, skips existing files: `python3 scripts/download.py core|rest_nogesamt|rest data/haushaltsplan`
- Rebuild the CSV: `python3 scripts/combine_rohdaten.py` (aborts on header, code-width or duplicate-Titel deviations)
- Rebuild Kapitel names (fetches ~250 portal pages, needs pypdf): `python3 scripts/scrape_kapitel_names.py`
- Rebuild the chart: `python3 scripts/build_chart.py scripts/chart_data.json scripts/palette_final.json docs/v01.html`
- Syntax-check the generated page before publishing: extract the `<script>` body and run `new Function(js)` with bun.
- Republish the chart with the Artifact tool using the same file path; that keeps the existing URL.

## Conventions
- Edition directories and the CSV `edition` column use `<year>`, `<year>_Nachtrag_<n>`, `<year>_Entwurf`.
- Never rename or re-encode downloaded files; derived files get distinct names (`*_zusammengefuegt.pdf`, `.xlsx` beside `.xls`).
- Codes stay strings, padded to widths 2/3/3/2/3 (Einzelplan, Kapitel, Gruppe, Zählnummer, Funktion).
- Edit `scripts/chart_template.html`, then rebuild; `/*__PAYLOAD__*/` is where data and palette are injected.
- Chart text is German with official ministry names; code and docs are English.
- Name tables are generated; a name the generator cannot derive goes into `data/code_lists/*_overrides.csv` with its evidence in `source`, never into the generated file by hand.

## Pitfalls
- The WebFetch tool fails on haushalt.fm.nrw.de (certificate chain); use `curl` or Python urllib.
- Portal directory listings return 403; file names must be scraped from `hp_XX.html`. CKAN lists some `http://` URLs; use `https://`.
- A Nachtrag page lists only the Einzelpläne and Kapitel it amends. Take names from the regular plan and overlay the Nachtrag; the regular 2017 plan still carries the previous cabinet's names.
- The ministry's XLS stores codes as numbers, so leading zeros are gone (Kapitel 010 appears as 10); pad before joining.
- Shell is zsh: an unquoted `$var` is not word-split; pass file lists through `xargs` or `${=var}`.
- Tools on this machine: no node, `bun` at `/opt/homebrew/bin/bun`; LibreOffice at `/opt/homebrew/bin/soffice`; system Python 3.9 with `pypdf` only, no pandas/openpyxl, so `.xlsx` is read with `zipfile` in `combine_rohdaten.py`.
- `~$*.xlsx` files are Excel lock files from a sheet the user has open; ignore them.

## Do not
- Overshoot. Build the smallest next step from README "Next steps" that is useful alone, verify it, stop. No scaffolding for later steps, no new infrastructure (database, build system, framework) before the step that needs it; ask first.
- Add, delete or regenerate files under `data/` without asking; downloads are large and slow.
- Hand-edit `docs/v01.html`; it is generated. New explorer versions go beside it as `docs/vNN.html` plus one entry in the `VERSIONS` list of `docs/index.html`; old versions stay.
- Change which colour an Einzelplan has; colour follows the number so readers can learn it.
- Commit; the user commits.

## Verify
- CSV: for every edition, revenue (Gruppe < 400) equals expenditure (Gruppe ≥ 400); totals 2025 = 105,461,288,300 € and 2026 = 112,322,208,500 € match the Haushaltsgesetz.
- Downloads: `file` reports a PDF or Composite Document for every file; no `.part` files remain.
- Chart: syntax check passes, then open the published page at about 1400 px and screenshot both charts and the timeline; year labels must not collide.
