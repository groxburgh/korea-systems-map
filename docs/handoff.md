# Handoff: where we left off (20 December 2026)

Read this first, then [goal.md](goal.md) and [data-check.md](data-check.md).

## What we did

1. **Set a goal.** The repo had started with no overarching goal. We chose one: show
   how much smaller the walkable world is for an older person in a hillside
   neighbourhood, and which doctors fall outside it. The first version is a web map of
   the Naksan hillside in Seoul: click any point and see how far a 30-year-old and an
   80-year-old can walk in 15 minutes, with the primary care clinics in the gap
   highlighted. The decisions were made on a voice call; check `goal.md` reads right.
2. **Checked the data.** Population data holds at dong level, not street level. That is
   enough, because the walk starts from any clicked point.
3. **Counted older people living alone in every dong.** `pipeline/older_alone_by_dong.py`
   reads two Ministry of the Interior and Safety files (kept in `data/raw/`) and writes
   `data/people/older-alone-by-dong.json`. Nationally 29.9% of residents aged 65+ are
   registered as living alone; across the five Naksan dongs 32.9% (3,654 people);
   창신1동 45.9%, in the top 2% of 3,124 dongs. The register overstates living alone by
   about 1.4 times against the census.
4. **Checked the walking network.** OpenStreetMap, read through Overture Maps, has 158
   stair segments and 136 alleys around Naksan. Completeness is unknown.

## Where it stands

| Piece | State |
|---|---|
| Goal and pilot area | Done: 이화동, 창신1·2·3동 (Jongno), 삼선동 (Seongbuk) |
| Older people living alone | Done, Nov 2026 data, all dongs |
| Walking network | Extracted once, not committed (script below) |
| Clinics | **Not done.** data.go.kr stopped answering from the cloud session |
| Elevation | Not started |
| Dong boundaries for the map | Not started |
| Walking speeds by age, slope penalty | Not chosen. Needs a published source before any number is used |
| The map itself | Not started |

## How to continue, in order

1. **Get the clinic list.** HIRA's national hospital, clinic and pharmacy list:
   <https://www.data.go.kr/data/15051059/fileData.do> (30 Sep 2026 edition, no
   login). Easiest is for Greg to download it in a browser and commit it to
   `data/raw/`. Then confirm it has coordinates and a specialty field, and filter to
   primary care in the five dongs: internal medicine (내과), family medicine
   (가정의학과), general practice (일반의원), and public health centres and branches
   (보건소, 보건지소).
2. **Commit the walking-network extract** as a pipeline script (below), for the five
   dongs, and look at the stairs on a map against satellite imagery.
3. **Elevation.** Try the Copernicus 30 m DEM on AWS (reachable from the cloud
   session); find out whether the national NGII model is finer and obtainable.
4. **Choose walking speeds** for a 30-year-old and an 80-year-old, and a slope penalty,
   each from a named study.
5. **Build the first map**: click a point, draw both 15-minute areas, highlight
   clinics in the gap. Static site, no build step, as the rest of the repo.
6. Then test it against real walks: time two or three routes on the hill.

## Open questions

- Should orthopaedic (정형외과) and Korean medicine (한의원) clinics count? Older
  people may rely on them heavily; not checked.
- Lead the story with 창신1동, the dong with the highest share?
- Keep or retire the earlier province migration map in the README?

## Practical notes for the cloud session

- **data.go.kr** is allowed in the environment, but connections often drop, and late
  in the session they failed entirely. Use retries. A file download is three steps:
  1. POST `/tcs/dss/selectFileDataDownload.do` with `publicDataPk`,
     `publicDataDetailPk` (the `uddi:...` from the page's `fn_fileDataDown(...)`),
     `atchFileId=` (empty), `fileDetailSn=1` and `publicDataTyCode=PR0051`.
     It returns `atchFileId` and `dataNm`.
  2. POST `/cmm/cmm/check-limit.json` with `atchFileId` and `fileDetailSn`.
     If it answers `needCaptcha: true`, stop: do not get round the captcha.
  3. GET `/cmm/cmm/fileDownload.do?atchFileId=...&fileDetailSn=...&dataNm=...`.
  Files are CP949-encoded CSV.
- **The public Overpass server** (overpass-api.de) is at capacity and asks automated
  users to run their own copy, so don't use it. Use Overture's files on S3 instead.
- **Overture extract.** Release `2026-12-16.0`, needs `pip install pyarrow`:

```python
import os, pyarrow.fs as fs, pyarrow.dataset as ds, pyarrow.parquet as pq
W, S, E, N = 126.998, 37.570, 127.022, 37.592   # box around Naksan; tighten to the dongs
s3 = fs.S3FileSystem(anonymous=True, region="us-west-2",
                     proxy_options=os.environ.get("HTTPS_PROXY"),
                     tls_ca_file_path="/root/.ccr/ca-bundle.crt")  # cloud session's proxy CA
d = ds.dataset("overturemaps-us-west-2/release/2026-12-16.0/theme=transportation/type=segment/",
               filesystem=s3, format="parquet")
f = lambda k: ds.field(("bbox", k))
t = d.to_table(columns=["id", "geometry", "subtype", "class", "subclass", "connectors", "names", "sources"],
               filter=(f("xmax") >= W) & (f("xmin") <= E) & (f("ymax") >= S) & (f("ymin") <= N))
pq.write_table(t, "naksan_segments.parquet")    # took about 8 seconds; 2,771 segments
```

  Overture's transportation theme comes from OpenStreetMap; from memory it carries the
  ODbL licence. Confirm before publishing.
