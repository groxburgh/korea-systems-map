# Korea as a system

A map of South Korea seen as a system: the organisations that publish its public
data, and the flows that data describes. Flows are sorted into four kinds, people,
money, information and work, following a systems framework built on chapter 9 of
Josh Kaufman's *The Personal MBA* (see [docs/framework.md](docs/framework.md)).

The work follows **Gall's Law**: start with the smallest version that works, and grow
it one step at a time, only once each step works.

## Step 1: people moving between provinces

One dataset, one flow, one map. The page shows, for one year, how many people
moved between each pair of South Korea's 17 provinces:

- a map coloured by net migration (moved in from other provinces, minus moved out);
- click a province to draw its five largest flows out, or in;
- a sorted bar chart of net migration, and a table view;
- a "where this comes from" panel listing each publisher, its access terms, and
  when it was last checked.

**Status: the page and the pipeline work on synthetic test data. No real data has
been fetched yet.** Open `index.html?demo=1` to see the layout. Every number in
demo mode is made up and the page says so.

### What is left before real data appears

The table is set in [`pipeline/sources.json`](pipeline/sources.json): KOSIS
`orgId=101`, `tblId=DT_1B26003_A01`. It has not been fetched yet.

1. Add the KOSIS API key as a repository secret named `KOSIS_API_KEY`
   (Settings, Secrets and variables, Actions). Never commit it or paste it anywhere.
2. Run the `Fetch people data (KOSIS)` workflow from the Actions tab.

The run prints what the table really holds (title, items, periods, region names),
saves KOSIS's answer unchanged in `data/raw/`, and writes the map's file to
`data/people/`. If the table holds several measures it stops and lists them, and
one is then chosen in `sources.json`. Whether KOSIS answers requests from GitHub's
servers abroad is not yet known; if it does not, run the fetch locally.

**The first run on GitHub (8 December 2026) timed out** reaching kosis.kr after 60
seconds. One timeout does not prove KOSIS blocks GitHub's servers, but it is the
likeliest reading. The other route needs no key and no local setup: download the
table as CSV from its KOSIS page in a browser, then

```bash
python pipeline/import_kosis_csv.py kosis_migration_od downloaded.csv
```

It reads both layouts KOSIS offers (periods across the top, or one row per value)
and both encodings, prints what it found, and stops if anything is unclear. It has
been tested only on synthetic files shaped like my understanding of a KOSIS
download, not yet on a real one.

## Run it

```bash
python -m unittest discover tests                    # pipeline tests, standard library only
KOSIS_API_KEY=... python pipeline/fetch_kosis.py kosis_migration_od
python -m http.server 8000                           # then open http://localhost:8000
```

No build step and no Python dependencies. The page uses d3 7.9.0 and
topojson-client 3.1.0, vendored in `vendor/` with their ISC licences.

## Layout

| Path | What it is |
|---|---|
| `index.html`, `app.js`, `style.css` | The page |
| `pipeline/fetch_kosis.py` | Fetches one KOSIS table and writes a normalised flow file |
| `pipeline/import_kosis_csv.py` | Reads a table downloaded by hand from the KOSIS site |
| `pipeline/sources.json` | Which tables to fetch, and whether each is verified |
| `pipeline/regions.py` | The 17 provinces and every name publishers use for them |
| `data/catalog/publishers.json` | The publishers mapped so far: the "who publishes" half of the map |
| `data/geo/` | Province outlines (KOSTAT 2018, via southkorea/southkorea-maps) |
| `data/people/` | Fetched data (empty until the first real fetch) |
| `data/raw/` | Each publisher's answer as received |
| `tests/` | Tests and the synthetic fixture |

## Honesty rules for this repository

- No number appears on the page unless it came from a named publisher's file, with
  the request recorded (key removed). Synthetic data is labelled on screen.
- A source is marked "checked" only with the date and what was checked.
- Known limits are written down, not hidden. Current ones:
  - The province outlines are from 2018. Gangwon (2023) and Jeonbuk (2024) were renamed
    since; the pipeline accepts both names. Gunwi County moved from North Gyeongsang
    to Daegu in July 2023, so recent data will not match the 2018 outlines exactly
    there. I believe this is the only province-level boundary change since 2018, but
    have not confirmed it.
  - The KOSIS response field names (`C1_NM`, `C2_NM`, `DT`, `PRD_DE`, `ITM_ID`) are an
    assumption until the first real run, which prints the fields it received.

## Next steps (only once step 1 works on real data)

1. Births and deaths by province, so each province's population becomes a stock
   with flows in and out.
2. Cross-check migration against the Ministry of the Interior and Safety's
   resident-registration API on data.go.kr.
3. The money layer, starting from the Bank of Korea's ECOS.
