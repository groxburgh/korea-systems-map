# Data check, 20 December 2026

Can public data support [the goal](goal.md)? Checked by reading each dataset's page on
20 December 2026, not by downloading the files. "Checked" means the page was read;
"not confirmed" means it was not.

## Verdict

The population side holds at **dong level, not street level**. That is enough for the
first version, because the walking comparison starts from any clicked point and does
not need to know where each person lives. The real risk is the walking network:
stairs, missing pavements and slope.

## Older people living alone

| Source | Finest level | What it gives | State |
|---|---|---|---|
| Ministry of the Interior and Safety, one-person households by sex and age ([data.go.kr 15097973](https://www.data.go.kr/data/15097973/fileData.do)) | Every eup, myeon and dong (3,620 rows) | Single year of age, by sex. Monthly; latest 30 Nov 2026. CSV, no login, no licence limits. | Checked: page and column list |
| Statistics census (등록센서스, 국가데이터처) | National in what was seen | 2.456 million one-person households aged 65+ in 2025 | Seen in search summaries of the July 2026 release, not in the release itself |
| Seoul "citizen life" telecom data ([OA-22266](https://data.seoul.go.kr/dataList/OA-22266/F/1/datasetView.do), [about](https://data.seoul.go.kr/dataVisual/seoul/seoulLiving.do)) | Seoul dongs | One-person households by sex and age, with calling, movement and spending indices: a possible isolation signal | Checked. Latest file Dec 2025, so it may have stopped. Values of 5 or fewer hidden; ages 75+ flagged as unreliable. Raw data may not be redistributed. |
| SGIS grid statistics ([15141768](https://www.data.go.kr/data/15141768/fileData.do)) | 100 m and 500 m grid | Population, households, housing | Whether age is included: not confirmed |

**Registered is not the same as living alone.** The register counts address
registrations (세대), not households. Families split registrations, and people in care
homes stay registered at home. One press report put one-person registrations at 42% of
all registrations against a census one-person share of 34% ([Munhwa Ilbo](https://www.munhwa.com/article/11405208); the figures' dates are unclear).
Check: sum the register's 65+ one-person columns nationally and compare with the
census figure, once confirmed from the release.

**Dong is the floor.** Smaller units (통, 반) appear in a resident-register API, but as
far as I recall their boundaries are not public, so they cannot be mapped.

## Services, network, terrain

| Need | Best source found | State |
|---|---|---|
| Clinics | HIRA national list of hospitals, clinics and pharmacies ([15051059](https://www.data.go.kr/data/15051059/fileData.do)), quarterly CSV, KOGL type 1 | Exists. Coordinates and specialty columns in the file not confirmed. HIRA's pharmacy API takes coordinates as input. |
| Senior centres (later) | National village hall and senior centre standard data ([15114136](https://www.data.go.kr/data/15114136/standard.do)), with latitude and longitude | Exists; quality varies by local government |
| Heat and cold shelters (later) | No single national file found. Seoul's has coordinates ([OA-21065](https://data.seoul.go.kr/dataList/OA-21065/S/1/datasetView.do)) | Fragmented |
| Bus stops (later) | Ministry of Land national bus stop locations, latitude and longitude, yearly snapshot | Exists |
| Walking network | OpenStreetMap; Seoul's footpath network ([OA-21208](https://data.seoul.go.kr/dataList/OA-21208/S/1/datasetView.do)), base year 2020, with crossings and footbridges | Both exist; quality on the hill untested |
| Elevation | Copernicus 30 m DEM; NGII DEM via the national map platform | 30 m misses stairs and short alleys; NGII resolution not confirmed |

## Access

- data.go.kr files download without logging in. Its APIs need an account with Korean
  phone or i-PIN identity checks (from an unofficial guide; whether foreign residents
  can register is not confirmed).
- The cloud environment used on 20 December 2026 could not reach data.go.kr or the
  Overpass API (blocked by its network settings); it could reach the Copernicus DEM.

## For comparison (resident register, Nov 2026)

Share of residents aged 65+: Busan 26.4%, Seoul 21.3%, our calculation from the
[Ministry's table](https://jumin.mois.go.kr/etcStatOldAge.do).
