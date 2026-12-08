"""The 17 province-level regions (시도) and the names each publisher uses for them.

Publishers rename regions over time. Gangwon became 강원특별자치도 in 2023 and
Jeonbuk became 전북특별자치도 in 2024, so one region can arrive under more than one
name. Every name we accept maps to one stable key, which is also what the map uses.
"""

# key: (Korean name used on the 2018 map, English name, other accepted names)
REGIONS = {
    "seoul": ("서울특별시", "Seoul", ["서울"]),
    "busan": ("부산광역시", "Busan", ["부산"]),
    "daegu": ("대구광역시", "Daegu", ["대구"]),
    "incheon": ("인천광역시", "Incheon", ["인천"]),
    "gwangju": ("광주광역시", "Gwangju", ["광주"]),
    "daejeon": ("대전광역시", "Daejeon", ["대전"]),
    "ulsan": ("울산광역시", "Ulsan", ["울산"]),
    "sejong": ("세종특별자치시", "Sejong", ["세종"]),
    "gyeonggi": ("경기도", "Gyeonggi", ["경기"]),
    "gangwon": ("강원도", "Gangwon", ["강원", "강원특별자치도"]),
    "chungbuk": ("충청북도", "North Chungcheong", ["충북"]),
    "chungnam": ("충청남도", "South Chungcheong", ["충남"]),
    "jeonbuk": ("전라북도", "North Jeolla", ["전북", "전북특별자치도"]),
    "jeonnam": ("전라남도", "South Jeolla", ["전남"]),
    "gyeongbuk": ("경상북도", "North Gyeongsang", ["경북"]),
    "gyeongnam": ("경상남도", "South Gyeongsang", ["경남"]),
    "jeju": ("제주특별자치도", "Jeju", ["제주", "제주도"]),
}

# Regions formed by merging others. Gwangju and South Jeolla became one unit,
# 전남광주통합특별시, on 1 July 2026 (short name 광주특별시). KOSIS then reports the
# merged unit and leaves the two old rows at zero. No official English name was
# found, so the English label here is ours.
# key: (Korean name, English label, other accepted names, parts, in force from)
MERGED = {
    "jeonnam_gwangju": ("전남광주통합특별시", "Jeonnam-Gwangju", ["광주특별시"], ["gwangju", "jeonnam"], "2026-07-01"),
}

_LOOKUP = {}
for _key, (_ko, _en, _aliases) in REGIONS.items():
    for _name in [_ko, _en, *_aliases]:
        _LOOKUP[_name.strip()] = _key
for _key, (_ko, _en, _aliases, _parts, _since) in MERGED.items():
    for _name in [_ko, _en, *_aliases]:
        _LOOKUP[_name.strip()] = _key


def region_key(name):
    """Return the stable key for a region name, or None for anything else
    (for example the national total, 전국)."""
    return _LOOKUP.get((name or "").strip())


if __name__ == "__main__":
    # Writes the lookup the web page uses, so names live in one place.
    import json
    from pathlib import Path

    out = Path(__file__).resolve().parent.parent / "data" / "geo" / "regions.json"
    table = {k: {"ko": ko, "en": en, "names": [ko, en, *al]} for k, (ko, en, al) in REGIONS.items()}
    for k, (ko, en, al, parts, since) in MERGED.items():
        table[k] = {"ko": ko, "en": en, "names": [ko, en, *al], "parts": parts, "since": since}
    out.write_text(json.dumps(table, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"wrote {out}")
