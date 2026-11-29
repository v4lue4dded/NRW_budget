# Working in this repo

## Start here
- `README.md`: Goal, then Layout and Key concepts (hierarchy, economic classification, CSV columns, what an edition is).
- `GBD_TAKEAWAYS.md` before designing any pipeline or page; it is the agreed design playbook.
- `scripts/combine_rohdaten.py` defines the CSV schema; `scripts/build_v02_data.py` the explorer's data file; `docs/v02.html` and `docs/v03.html` are the explorers (plain JS, no build step; v03 was derived from v02 and differs in the navigation part only); `scripts/chart_template.html` is v01.

## Commands
- Re-download, resumable: `python3 scripts/download.py core|rest_nogesamt|rest data/haushaltsplan`
- Rebuild the CSV: `python3 scripts/combine_rohdaten.py` (aborts on header, code-width or duplicate-Titel deviations)
- Rebuild Kapitel names: `python3 scripts/scrape_kapitel_names.py` (fetches ~250 portal pages, can take ten minutes, needs pypdf)
- Rebuild the v02 data after any CSV or name-table change: `python3 scripts/build_v02_data.py` (aborts if a Kapitel lacks a name or totals drift from `chart_data.json`)
- Test a page: `cd docs && python3 -m http.server 8765`, open `http://127.0.0.1:8765/v02.html`. `file://` cannot fetch the data and the browser tool refuses `file://` URLs anyway.
- Rebuild v01: `python3 scripts/build_chart.py scripts/chart_data.json scripts/palette_final.json docs/v01.html`
- Syntax-check a page before publishing: extract the `<script>` body and run `new Function(js)` with bun.
- Republishing v01 with the Artifact tool: same file path keeps the existing URL.

## Conventions
- Edition directories and the CSV `edition` column use `<year>`, `<year>_Nachtrag_<n>`, `<year>_Entwurf`.
- Never rename or re-encode downloaded files; derived files get distinct names (`*_zusammengefuegt.pdf`, `.xlsx` beside `.xls`).
- Codes stay strings, padded to widths 2/3/3/2/3 (Einzelplan, Kapitel, Gruppe, Zählnummer, Funktion).
- Name tables are generated; a name the generator cannot derive goes into `data/code_lists/*_overrides.csv` with its evidence in `source`, never into the generated file by hand.
- Edit `scripts/chart_template.html` and rebuild for v01 (`/*__PAYLOAD__*/` is the injection point). A new explorer version is `docs/vNN.html` plus one entry in the `VERSIONS` list of `docs/index.html`; old versions stay.
- Page text is German with official names; code and docs are English.

## Pitfalls
- The WebFetch tool fails on haushalt.fm.nrw.de (certificate chain); use `curl` or Python urllib.
- Portal directory listings return 403; names and file names come from the `hp_XX.html` pages. CKAN lists some `http://` URLs; use `https://`.
- A Nachtrag page and a Nachtrag PDF cover only what the Nachtrag amends. Take names from the regular plan and overlay the Nachtrag; the regular 2017 plan still carries the previous cabinet's names, and Kapitel moved in a reorganisation year may be named nowhere that year.
- The ministry's XLS stores codes as numbers, so leading zeros are gone (Kapitel 010 appears as 10); pad before joining.
- Shell is zsh: an unquoted `$var` is not word-split; pass file lists through `xargs` or `${=var}`.
- Tools on this machine: no node, `bun` at `/opt/homebrew/bin/bun`; LibreOffice at `/opt/homebrew/bin/soffice`; system Python 3.9 with `pypdf` only, no pandas/openpyxl, so `.xlsx` is read with `zipfile`.
- `~$*.xlsx` files are Excel lock files from a sheet the user has open; ignore them.

## Do not
- Overshoot. Build the smallest next step from README "Next steps" that is useful alone, verify it, stop. No scaffolding for later steps, no new infrastructure (database, build system, framework) before the step that needs it; ask first.
- Add, delete or regenerate files under `data/` without asking; downloads are large and slow.
- Hand-edit `docs/v01.html`; it is generated.
- Change which colour an Einzelplan has in v01; colour follows the number so readers can learn it.
- Commit; the user commits.

## Verify
- CSV: for every edition, revenue (Gruppe < 400) equals expenditure (Gruppe ≥ 400); totals 2025 = 105,461,288,300 € and 2026 = 112,322,208,500 € match the Haushaltsgesetz.
- Downloads: `file` reports a PDF or Composite Document for every file; no `.part` files remain.
- Pages: syntax check passes; open at about 1400 px and screenshot; year labels must not collide; browser console shows no errors.
- v02 and v03: drill one path to the single Titel and check that every section's total equals the clicked segment above it; the sum over all Einzelpläne equals the v01 totals. In v03 also check that unfiltered lower levels sum to the whole budget.
