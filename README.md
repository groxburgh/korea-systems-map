# Korea as a system

A map of South Korea seen as a system: the organisations that publish its public
data, and the flows that data describes. Flows are sorted into four kinds, people,
money, information and work, following a systems framework built on chapter 9 of
Josh Kaufman's *The Personal MBA* (see [docs/framework.md](docs/framework.md)).

The work follows **Gall's Law**: start with the smallest version that works, and grow
it one step at a time, only once each step works.

**Goal, set 20 December 2026:** show how much smaller the walkable world is for an
older person in a hillside neighbourhood, and which doctors fall outside it, starting
with the Naksan hillside in Seoul. See [docs/goal.md](docs/goal.md) and the
[data check](docs/data-check.md). The province migration map below came first, before
there was a goal.

## Step 1: people moving between provinces

One dataset, one flow, one map. The page shows, for one year, how many people
moved between each pair of South Korea's 17 provinces:

- a map coloured by net migration (moved in from other provinces, minus moved out);
- click a province to draw its five largest flows out, or in;
- a sorted bar chart of net migration, and a table view;
- a "where this comes from" panel listing each publisher, its access terms, and
  when it was last checked.

**Status: the page shows real data for one month, October 2026**, from Statistics
Korea's table `DT_1B26003_A01`, downloaded by hand as CSV on 8 December 2026 (the
file is kept unchanged in `data/raw/`). The flows add up exactly to the file's own
national rows, for arrivals and for net migration in every region.

Read it with care:

- **It is one month.** Moves are seasonal, so one month says little about a trend.
  Annual data is the next thing to load.
- **16 regions, not 17.** Gwangju and South Jeolla merged into 전남광주통합특별시 on
  1 July 2026. KOSIS reports the merged region and leaves the two old rows at zero,
  so the map joins their outlines. No official English name was found; the label
  "Jeonnam-Gwangju" is ours.
- `index.html?demo=1` still shows synthetic test numbers, labelled as such.

### Getting data

The API route (`pipeline/fetch_kosis.py`, or the `Fetch people data (KOSIS)`
workflow with a `KOSIS_API_KEY` secret) has not worked yet: the one run on GitHub
(8 December 2026) timed out reaching kosis.kr after 60 seconds. One timeout does not
prove KOSIS blocks GitHub's servers, but it is the likeliest reading.

The route that works needs no key: download the table as CSV from
[its KOSIS page](https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1B26003_A01), then

```bash
python pipeline/import_kosis_csv.py kosis_migration_od downloaded.csv --item 이동자수
```

It reads both layouts KOSIS offers and both encodings, prints what it found,
cross-checks against the file's national rows, and stops if anything is unclear.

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
| `pipeline/older_alone_by_dong.py` | Older residents, and those registered as living alone, for every dong (see [docs/goal.md](docs/goal.md)) |
| `data/catalog/publishers.json` | The publishers mapped so far: the "who publishes" half of the map |
| `data/geo/` | Province outlines (KOSTAT 2018, via southkorea/southkorea-maps) |
| `data/people/` | The flow file the page reads; `older-alone-by-dong.json` for the new goal |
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
  - The KOSIS API response field names (`C1_NM`, `C2_NM`, `DT`, `PRD_DE`, `ITM_ID`) are an
    assumption: no API call has succeeded yet. The CSV route does not depend on them.

## Next steps

0. Annual migration data and a period switcher, so one month is not read as a trend.
1. Births and deaths by province, so each province's population becomes a stock
   with flows in and out.
2. Cross-check migration against the Ministry of the Interior and Safety's
   resident-registration API on data.go.kr.
3. The money layer, starting from the Bank of Korea's ECOS.
