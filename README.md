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

1. **A KOSIS API key.** KOSIS (Statistics Korea) gives keys to individual members,
   and sign-up needs Korean mobile phone verification.
2. **The exact table.** Open the KOSIS table for internal migration by province of
   origin and destination (국내인구이동통계, 전출지/전입지(시도)별 이동자수), use its
   OpenAPI "URL 생성" option, and copy `tblId`, `itmId` and the `objL` codes into
   [`pipeline/sources.json`](pipeline/sources.json). Do not commit the key.
3. **Run the fetch,** either locally or with the manual GitHub Action
   (`Fetch people data (KOSIS)`, which needs a `KOSIS_API_KEY` repository secret).
   Whether KOSIS answers requests from GitHub's servers abroad is not yet known; if
   it does not, run it locally.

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
| `pipeline/sources.json` | Which tables to fetch, and whether each is verified |
| `pipeline/regions.py` | The 17 provinces and every name publishers use for them |
| `data/catalog/publishers.json` | The publishers mapped so far: the "who publishes" half of the map |
| `data/geo/` | Province outlines (KOSTAT 2018, via southkorea/southkorea-maps) |
| `data/people/` | Fetched data (empty until the first real fetch) |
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
  - The KOSIS response field names (`C1_NM`, `C2_NM`, `DT`, `PRD_DE`) are my assumption
    and must be checked against a real response.

## Next steps (only once step 1 works on real data)

1. Births and deaths by province, so each province's population becomes a stock
   with flows in and out.
2. Cross-check migration against the Ministry of the Interior and Safety's
   resident-registration API on data.go.kr.
3. The money layer, starting from the Bank of Korea's ECOS.
