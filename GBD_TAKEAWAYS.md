# Design takeaways from the GBD repo for the NRW budget explorer

Written 2026-11-29 after reading `../GBD` (Global Burden of Disease explorer, built 2021–2025).
Purpose: capture the structure and the design language of that project so the same ideas can be
reused here, where the goal is a tool that lets a member of the Landtag drill down to any sum in
the NRW budget, see how it is composed, and see how it changed over time. Later the same model
should be able to take other Bundesländer.

The GBD repo is referenced by path so a future session can open the original files.

---

## 1. What the GBD repo is, in one paragraph

A static web page (`docs/modern_gbd_v19.html`, served from `docs/` via GitHub Pages) that shows
deaths, years of life lost and population for every country, sex, age group and cause of death,
for two user-chosen years, as a set of linked tables and maps. All numbers are **sums** computed
from a pre-aggregated cube built in DuckDB by a numbered pipeline of Python and SQL scripts.
The browser never receives the raw data. It asks for exactly the aggregates it needs, by a hash
of the filter combination, out of ~4,100 static JSONL shards using HTTP range requests.

---

## 2. Repository structure of GBD

```
GBD/
  links.txt                      exact IHME query permalinks per download (provenance)
  my_config.py                   one shared DuckDB connection, repo paths, pandas options
  environment.yml                conda env
  s01_import_measure_data.py     zip csv -> parquet -> db01_import.measure
  s02_import_codebook.py         codebook csvs -> db01_import.info_*
  s03_import_population_data.py  -> db01_import.population
  s05_process_cause_hierarchy.sql cause tree -> db03_clean_tables.info_cause_hierarchy_l1..l4
  s06a_select_relevant_categories.sql  which years / age groups / sexes to keep
  s06b_process_location_hierarchy.sql  countries = location level 3
  s06c_combine_country_info.py   join UN M49 regions, 1:1 validated, rename dict for mismatches
  s07a_create_basis_table.sql    lookup tables + full cross-join "basis" tables with primary keys
  s07b_process_population.sql    population export + hard plausibility assertions
  s08_create_export_table.sql    long export: basis LEFT JOIN measures, COALESCE 0, *_present flags
  s09_create_basis_for_cachefilter_in_sql.py   generic: setup json -> distinct values, n:1 checks, CUBE, hashes
  s10_export_cachefilter_from_sql.py           shard the cube into docs/data_doc/cachefilter_hash_db_2/
  data/
    download/{measure,population}/   raw zips as downloaded
    intermediate/                    parquet / tsv caches
    duckdb/gdb_database.duckdb       the one database, schemas db01..db04
    export/                          csv exports for Power BI (old path)
  docs/                            the published site (GitHub Pages)
    modern_gbd_v01..v19.html       one self-contained page per version, kept side by side
    data_doc/                      json configs + the sharded aggregate db
    lib/                           vendored d3 v3, dc.js 2.2.2, crossfilter 1.4.8, chartcollection (c3),
                                   sha256, own helper functions, geojson
    old/, prompts/, test_htmls/    experiments
  old/, dev_code/, test_server/    experiments
  powerbi/                         the 2021 predecessor dashboards
```

DuckDB schemas mark the pipeline stage:

| Schema | Content |
|---|---|
| `db01_import` | raw tables exactly as downloaded, plus `info_*` codebook tables |
| `db02_processing` | small `relevant_*` lists that define the scope (years, age groups, sexes) |
| `db03_clean_tables` | tidy lookup tables with primary keys (`info_cause_hierarchy_l4`, `info_location_country`, `un_country_info`, `info_sex`, `info_year`) |
| `db04_modelling` | `export_basis_*`, `export_population`, `export_long`, then `*_cubed`, `*_cachefilter` |

Naming conventions: `info_` = lookup table, `relevant_` = scope filter, `export_` = output,
`l1_..l4_` = hierarchy level prefix, `*_val/_lower/_upper` = point estimate and interval,
`*_present` = flag that a value existed before `COALESCE(…, 0)`.

---

## 3. The design language worth transferring

### 3.1 Sums first, ratios last

Every stored and transmitted number is additive: deaths, years of life lost, population, each as
val/lower/upper. Ratios (years of life lost per person, percent change between the two selected
years) are computed **at display time from the already summed values**. Nothing is ever averaged
and no ratio is ever summed. See the table column definitions in `docs/modern_gbd_v19.html`
(`common_columns`) and `combineDicts(…, ratio)` for the maps.

For NRW this means: store Euro amounts per leaf (Titel per edition), sum them up any hierarchy,
and only then compute shares of total, change between years, per-capita values, plan-vs-actual
differences.

### 3.2 A complete basis, then left-join the facts

`s07a` builds `export_basis_population` as the **cross join** of every year, country, age group
and sex, and `export_basis_measures` as that cross joined with every leaf cause. `s08` then
`LEFT JOIN`s the measures and `COALESCE`s missing values to 0, keeping a `*_present` flag.
Result: every combination exists exactly once, "no data" and "zero" are distinguishable, and
every sum over any subset is comparable with every other.

For NRW: the natural basis is edition × Titel, where a Titel that does not exist in an edition
gets 0 and `present = 0`. This is what makes "how did this sum change over time" honest: a Titel
that disappears shows as 0, not as a missing row.

### 3.3 Hierarchies are derived columns of one leaf column

The cube is built only over **base (leaf) columns**: `year`, `location_name`,
`sex_name__age_group_name_sorted`, `l4_cause_name`. Every higher tier is a derived column that
is an n:1 function of a base column, declared in `docs/data_doc/gbd_setup_info.json`:

```json
"derived_categories_dict": {
  "region_name":     "location_name",
  "sub_region_name": "location_name",
  "sex_name":                "sex_name__age_group_name_sorted",
  "age_cluster_name_sorted": "sex_name__age_group_name_sorted",
  "l1_cause_name": "l4_cause_name", "l2_cause_name": "l4_cause_name", "l3_cause_name": "l4_cause_name"
}
```

`s09` **asserts** the n:1 property (a leaf value must map to exactly one parent) and writes
the mapping to `gbd_derived_col_dict.json`. The front end resolves a filter on a derived column
by expanding it to the leaf values, so the cube never needs the derived columns at all.

Two tricks in `s05_process_cause_hierarchy.sql` are worth copying:

* **Pad the tree to uniform depth.** Where a level-3 cause has no level-4 children, the level-3
  row is reused as its own level-4 leaf with the name prefixed `l3-`. Every leaf then sits at the
  same depth, so one leaf column covers the whole tree.
* **Drop overlapping groupings.** GBD's top level contains "Total cancers", "Total burden related
  to hepatitis B" and similar roll-ups that duplicate other branches. They are excluded so that
  the hierarchy **partitions** the data and sums never double count.

For NRW the hierarchies partition by construction (Einzelplan > Kapitel > Titel; Hauptgruppe >
Obergruppe > Gruppe; Hauptfunktion > Oberfunktion > Funktion), but the same guard matters for
anything added later, e.g. "Personalausgaben" as a convenience group must be defined as a set of
Gruppen, not as an extra branch.

### 3.4 Labels that sort correctly as strings

`s07a` maps `'<1 year'` to `'00 years'`, `'5-9 years'` to `'05-09 years'`, and adds a coarser
`age_cluster_name_sorted` (`'00-14 years'` …). Zero-padded labels sort lexically in the right
order, which removes a whole class of front-end sorting code. The NRW CSV already does this for
codes (`einzelplan` `01`, `kapitel` `010`, `gruppe` `071`); keep it for every label.

### 3.5 Two filter sets, side by side

The page keeps `currentFilters = {0: {...}, 1: {...}}`. Set 0 and set 1 differ only in the
year, chosen with two draggable vertical lines on a population timeline (`c3.Plot.Layer.Line.Vertical`
with `snapToValidYear`). Every table cell shows `A → B` and a change column; the three world maps
show A, B and the change. Selecting a country or a cause applies to both sets.

For a parliamentarian this is the core interaction: pick two budget years, see every sum at both
points and the change, drill down to where the change comes from.

### 3.6 One table per tier, all linked

The page is a column of tables: region, sub-region, country (paginated, searchable), sex, age
cluster, age group, cause L1, cause L2. Rows are selectable (`selectable: 'multi'`); a selection
becomes a filter on every other table, exactly like crossfilter's "select here, everything else
updates". Cells carry inline bar visualisations (`vis: 'bar'`) and colour scales (`vis: 'color'`)
so magnitude is visible without reading numbers. A banner at the top lists the active filters.

The drill-down an MP needs is the same shape: Einzelplan table > Kapitel table > Titel table,
with the Gruppe and Funktion tables beside them showing the same selection sliced differently.

### 3.7 Every aggregate has a canonical address

`s09` builds for every cube row an identifying string in fixed column order,

```
year: 2019 | location_name: _All_ | sex_name__age_group_name_sorted: _All_ | l4_cause_name: Stroke
```

and keys the row by `substr(sha256(identifying_string), 1, 32)`. The front end rebuilds the same
string from its filter dict (`buildIdentifyingString` in `docs/lib/myHelperFunctions/helperFunctionsGuidedSearch.js`),
hashes it with a vendored `sha256.js`, and looks the hash up. Benefits: deterministic lookup with no
query language, trivial caching (`cachedHashes`), and impossible combinations (a region filter plus
a country outside that region) are detected before any request and answered with zeros
(`enrichFilters` → `possibleCombination`).

Even if the NRW explorer loads all data into the browser, "an aggregate is identified by its
filter dict in canonical column order" is a good contract between pipeline and page.

### 3.8 Preload the coarse aggregates, lazy-load the fine ones

Each cube row gets a `priority` = number of dimensions that are not `_All_` (plus one if the year
is not the first or last). Rows with priority ≤ 2 are exported into `priority_0/1/2.jsonl` and
loaded at start; everything else is fetched on demand by hash. The GBD cube is 4.1 GB, so this
plus HTTP range requests with an interpolation search inside a shard (`guidedSearchRange`) was
the only way to stay a static site.

The NRW data is roughly a hundred times smaller (122k rows for the last edition of each year
2013–2027, 30 MB as CSV, a few MB compressed), so the sharded hash database is not needed. What
transfers is the principle: a static site, no server, coarse totals immediately, detail on demand.

### 3.9 Hard assertions, not silent fixes

The SQL ends with `SELECT CASE WHEN NOT (...) THEN error('negative pop or zero pop or missing pop') END`;
Python raises on nulls in dimension columns and on n:1 violations; the UN region join is
`validate="1:1"` with an explicit rename dict for the five country names that differ. Mismatches
stop the pipeline. Keep this habit; budget data has the same traps (a Kapitel renumbered between
cabinets, a Titel whose Zweckbestimmung changes, a Nachtrag that drops a title).

### 3.10 Scope is declared as data, not as code

`db02_processing.relevant_year / relevant_age_group_name / relevant_sex_name` are small tables
that say which values are in scope. `gbd_setup_info.json` says which columns are base, which are
derived, which are measures and what the "all" marker is. The generic steps (`s09`, `s10`, the
front end) read these instead of hard-coding column names. One file should define the contract
for both sides.

Lesson from GBD's current state: the Python export (June 2025) was renamed to
`base_categories_ordered_list`, `_All_`, and `cachefilter_hash_db_2/*.jsonl`, while the helper
JS still reads `setup_info.dimension_cols_ordered_dict`, uses `"All"`, and fetches from
`cachefilter_hash_db/*.json`. The two halves drifted because the contract lived in two places.

### 3.11 Provenance and versions

`links.txt` records the exact query permalink and download id for every dataset pulled from the
IHME tool, in reverse chronological order with the older ones marked `OLD`. Page versions are
kept side by side (`modern_gbd_v01.html` … `v19.html`), experiments go to `old/` or `dev_code/`.
This repo's README and `data/haushaltsplan/manifest.json` already play the role of `links.txt`.

### 3.12 Visual style, as practised in GBD

* Plain and dense: sans-serif, light grey table headers, 1 px borders, no framework CSS.
* Numbers right-aligned with thousands separators (`d3.format(',')`), rounded to integers,
  `A → B` in one cell rather than two columns.
* Inline bars behind cell values; diverging colour scale for change columns, sequential for levels.
* A loading log with timings on screen while data loads, then the page appears at once.
* No build step: one HTML file, vendored libraries, works from `file://` or a local server
  (`.vscode` live server on port 5502) and from GitHub Pages unchanged.

---

## 4. Mapping GBD concepts onto the NRW budget

| GBD | NRW budget |
|---|---|
| `year` (11 values) | `jahr` 2013–2027 from the Rohdaten, plus `edition` (Plan, Nachtrag n, Entwurf). The basis is edition × Titel; "one value per year" uses `letzte_fassung = 1`. |
| `location_name` → `sub_region_name` → `region_name` | `titel` (einzelplan+kapitel+gruppe+zaehlnummer, ~17,400 keys) → `kapitel` (350) → `einzelplan` (17). Later a `land` column above Einzelplan for other states. |
| `l4_cause_name` → l3 → l2 → l1 | `gruppe` (219) → `obergruppe` (63) → `hauptgruppe` (10), and independently `funktion` (228) → `oberfunktion` (66) → `hauptfunktion` (10). Both are federal standards (Gruppierungsplan, Funktionenplan), so they are the tiers that stay comparable across Länder. |
| `sex_name__age_group_name_sorted` combined leaf | `einnahme/ausgabe` is a derived column of `gruppe` (< 400 revenue, ≥ 400 expenditure), `titelgruppe` a derived column of `zaehlnummer`. |
| measures `deaths/daly/yld/yll` val+lower+upper | `ansatz_jahr`, `ansatz_vorjahr`, `ist_vorvorjahr`, `verpflichtungsermaechtigung`. All additive. |
| `population` as second table for per-person ratios | a small `population` (NRW Einwohner per year) or price-index table for per-capita and real-terms ratios; both are sums or indices joined on `jahr` and applied after summing. |
| "YLL per person" and its change | share of Gesamtausgaben, change A → B, Ist / Ansatz, Ansatz(Y) vs Ansatz_vorjahr in the Y+1 plan. |

"How we got here" has a richer time axis than GBD had. For one Titel and one year there are
several observations: the regular plan, each Nachtrag, the `ansatz_vorjahr` column of the next
year's plan (what the next plan assumed about this year) and the `ist_vorvorjahr` column two years
later (what was actually spent). Modelled in GBD style these are rows of one long table keyed by
(titel, jahr_referenced, edition_observed, measure), which makes the trail Plan → Nachtrag → Ist a
plain time series per leaf, and gives a strong plausibility check: `ansatz_vorjahr` in the first
edition of year Y+1 should equal `ansatz_jahr` in the last edition of year Y.

Names are the main gap compared with GBD, which had a codebook. The Rohdaten carry only codes
and the Titel text. Needed lookup tables (`info_` tables in GBD terms):

* Einzelplan names per year: already in `scripts/chart_data.json` (`names`, `latestName`).
* Kapitel names: from the portal's per-Einzelplan HTML pages (`daten/html/hp_XX.html` list every
  Kapitel with its heading) or from the Gesamtdokument PDF bookmarks.
* Gruppe and Funktion names: the Gruppierungs- and Funktionenübersicht in each Gesamtdokument
  (in 2002 these are the separate files `hg/grupp.pdf` and `hg/funkt.pdf`); the code lists are
  the same across Länder, so one table serves future states.
* Titel name: `zweckbestimmung`, which changes over time for about 10 % of keys; keep the per-edition
  text and use the latest as the display name.

---

## 5. Suggested shape for this repo, following the GBD conventions

```
scripts/           existing crawler, downloader, merger, combine_rohdaten, build_chart
pipeline/          numbered steps, one DuckDB file, same schema stages as GBD
  config.py        connection + paths (GBD: my_config.py)
  s01_import_rohdaten.py          csv -> db01_import.rohdaten (codes as text)
  s02_import_code_lists.py        einzelplan / kapitel / gruppe / funktion names -> db01_import.info_*
  s03_build_hierarchies.sql       db03_clean_tables.info_titel, info_gruppe_l3, info_funktion_l3, …
  s04_build_basis.sql             edition x titel cross join, LEFT JOIN amounts, COALESCE 0, present flags, assertions
  s05_export_for_page.py          reads setup_info.json, checks n:1 for every derived column,
                                  writes docs/data/*.json (distinct values, derived maps, leaf table)
data/duckdb/nrw_budget.duckdb
data/code_lists/                 the extracted name tables as csv, versioned
docs/                            the published site, like GBD/docs
  index.html                     the explorer, versions side by side while iterating
  data/                          setup_info.json, dim_distinct_values.json, derived_col_dict.json, leaf data
  lib/                           vendored libraries
```

Decisions that GBD does not answer and that can be taken here when building:

* **Serving.** With this data size, shipping the leaf table (edition × Titel × measures) to the
  browser and summing with crossfilter is simplest and gives the real "select here, everything
  updates" behaviour. If other Länder and the Haushaltsrechnungen are added later, revisit:
  either GBD's sharded hash database or DuckDB-WASM reading parquet over HTTP range requests
  (the `../hyparquet` and `../duckdb_example` repos are relevant).
* **Libraries.** GBD's stack (d3 v3, dc.js 2.2, crossfilter 1.4, chartcollection tables) can be
  copied from `../GBD/docs/lib` and ported almost verbatim, which is the fastest route to the
  linked tables with inline bars. The existing `charts/einzelplan_ausgaben.html` uses modern
  vanilla d3; either works, the concepts above do not depend on the library.
* **Default comparison years.** GBD defaulted to 2000 → 2019. Here the natural default is the
  previous passed budget vs the current one (2026 → 2027 Entwurf).
