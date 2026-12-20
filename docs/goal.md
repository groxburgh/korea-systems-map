# Goal

*Set 20 December 2026. This page directs the project; change it on purpose, not by drift.*

## In one paragraph

Show, in a way anyone can feel, how much smaller the walkable world is for an older
person in a hillside neighbourhood, and which doctors fall outside it. The first
version is a web map of the Naksan hillside in Seoul. Click any point and see how far
a 30-year-old and an 80-year-old can walk in 15 minutes, uphill and down, with the
primary care clinics the younger walker reaches and the older one does not
highlighted.

## Who it is for

The public first: residents, journalists, anyone with a link. It ships as a static
site that costs nothing to host. Ward offices and charities are a later audience; the
way to reach them is sharp findings from the work, not connections made beforehand.

## The first version (Gall's Law: smallest thing that works)

| Part | Choice |
|---|---|
| Area | The Naksan hillside: 이화동 and 창신1·2·3동 in Jongno-gu, 삼선동 in Seongbuk-gu. Five administrative dongs in two districts. |
| Service | Primary care clinics only: clinics (의원) whose main specialty is internal medicine (내과) or family medicine (가정의학과), general practice clinics (일반의원), and public health centres and branches (보건소, 보건지소). |
| Comparison | 15 minutes on foot, a 30-year-old against an 80-year-old, with slope slowing both. |
| Interaction | Click anywhere: draw the area each walker can reach from that point, and highlight the clinics in the gap. |
| Explanation | One side panel: what is shown, which data, where it is weak. |
| Context | The number of people aged 65+ registered as living alone in the five dongs, from the resident register, labelled "registered". |

**Not in the first version:** other services (pharmacies, senior centres, shelters,
bus stops), other areas, a ranking or heat map of neighbourhoods, and any claim about
an individual. Each comes only after the first version works.

## What has to be true

| # | Assumption | State on 20 Dec 2026 |
|---|---|---|
| 1 | The walking network includes the hillside's stairs and alleys | **Partly answered.** OpenStreetMap (via Overture) has 158 stair segments and 136 alleys around Naksan; completeness unknown. Still the biggest risk. |
| 2 | Elevation data is fine enough for short, steep alleys | **Doubtful.** Copernicus 30 m is likely too coarse; the national (NGII) model's resolution is unconfirmed. |
| 3 | Clinic locations and specialties are published | The national HIRA list exists; coordinates and a specialty field in the file are not yet confirmed. |
| 4 | Walking speed by age, and how slope slows it, can be sourced | Not chosen. No speed goes into the map until it comes from a named study. |
| 5 | Older people living alone can be counted for the area | **Yes.** 3,654 of 11,108 residents aged 65+ (32.9%) in the five dongs are registered as living alone (Nov 2026). Registration overstates this, by about 1.4 times nationally. |

Details and sources: [data-check.md](data-check.md).

## How we will know it works

- The model's walking times match real walks: time two or three routes on the hill
  and compare.
- Someone seeing it for the first time understands it in under 30 seconds, without
  reading the panel.

## Open questions

- Should orthopaedic (정형외과) and Korean medicine (한의원) clinics count? I believe
  older people use them a lot, but have not checked; the definition above leaves them
  out.
- Many clinics are up a flight of stairs inside their building. That last barrier is
  out of scope for now, but it belongs in the panel's list of limits.
- The province migration map in the README came before this goal. Whether it stays
  in the repository is undecided.
