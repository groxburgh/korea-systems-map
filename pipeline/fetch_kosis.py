"""Fetch one KOSIS table and write it as a normalised flow file for the map.

Usage:
    KOSIS_API_KEY=... python pipeline/fetch_kosis.py kosis_migration_od
    python pipeline/fetch_kosis.py kosis_migration_od --from-file raw.json

--from-file normalises a response saved earlier, with no network call and no key.

Standard library only. The API key is read from the environment, is never
written to disk, and is removed from anything printed.
"""

import argparse
import datetime as dt
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from regions import region_key  # noqa: E402


def load_source(name):
    sources = json.loads((ROOT / "pipeline" / "sources.json").read_text("utf-8"))
    if name not in sources:
        sys.exit(f"Unknown source '{name}'. Known: {', '.join(sources)}")
    return sources[name]


def public_url(source):
    """The request URL without the key, safe to store and show."""
    return source["endpoint"] + "?" + urllib.parse.urlencode(source["params"])


def fetch(source):
    key = os.environ.get("KOSIS_API_KEY")
    if not key:
        sys.exit("KOSIS_API_KEY is not set.")
    if "REPLACE_ME" in source["params"].values():
        sys.exit("sources.json still has REPLACE_ME placeholders. Verify the table first.")
    params = dict(source["params"], apiKey=key)
    url = source["endpoint"] + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=60) as resp:
            body = resp.read().decode("utf-8")
    except Exception as exc:  # never echo the URL, it holds the key
        sys.exit(f"Request to KOSIS failed: {type(exc).__name__}: {str(exc).replace(key, '***')}")
    return json.loads(body)


def normalise(raw, source):
    """Turn KOSIS rows into {meta, flows}. Rows that are not region to region
    (national totals, unknown names) are counted and reported, not guessed at."""
    if isinstance(raw, dict):
        # KOSIS reports errors as an object, e.g. {"err": "...", "errMsg": "..."}
        sys.exit(f"KOSIS returned an error object: {json.dumps(raw, ensure_ascii=False)[:300]}")
    f = source["fields"]
    flows, skipped, periods, units = {}, {}, set(), set()
    for row in raw:
        o, d = region_key(row.get(f["origin"])), region_key(row.get(f["destination"]))
        if o is None or d is None:
            label = f"{row.get(f['origin'])} -> {row.get(f['destination'])}"
            skipped[label] = skipped.get(label, 0) + 1
            continue
        value = row.get(f["value"])
        try:
            count = float(str(value).replace(",", ""))
        except ValueError:
            skipped[f"non-numeric value {value!r}"] = skipped.get(f"non-numeric value {value!r}", 0) + 1
            continue
        periods.add(row.get(f["period"]))
        units.add(row.get(f["unit"]))
        flows[(o, d)] = flows.get((o, d), 0) + count
    if len(periods) > 1:
        sys.exit(f"Expected one period, got {sorted(periods)}. Narrow startPrdDe/endPrdDe.")
    return {
        "meta": {
            "title": source["title"],
            "publisher": source["publisher"],
            "request": public_url(source),
            "period": next(iter(periods), None),
            "unit": next(iter(units), None),
            "retrieved_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "rows_read": len(raw),
            "rows_skipped": skipped,
            "status": source.get("status", ""),
        },
        "flows": [{"from": o, "to": d, "count": c} for (o, d), c in sorted(flows.items())],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("--from-file", type=Path)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    source = load_source(args.source)
    raw = json.loads(args.from_file.read_text("utf-8")) if args.from_file else fetch(source)
    data = normalise(raw, source)
    out = args.out or ROOT / source["output"]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"Wrote {len(data['flows'])} flows for period {data['meta']['period']} to {out}")
    if data["meta"]["rows_skipped"]:
        print("Skipped rows:", json.dumps(data["meta"]["rows_skipped"], ensure_ascii=False))


if __name__ == "__main__":
    main()
