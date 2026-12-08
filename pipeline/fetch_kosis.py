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
from regions import MERGED, region_key  # noqa: E402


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
    params = dict(source["params"], apiKey=key)
    url = source["endpoint"] + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=60) as resp:
            body = resp.read().decode("utf-8")
    except Exception as exc:  # never echo the URL, it holds the key
        sys.exit(f"Request to KOSIS failed: {type(exc).__name__}: {str(exc).replace(key, '***')}")
    return json.loads(body)


def check_rows(raw):
    if isinstance(raw, dict):
        # KOSIS reports errors as an object, e.g. {"err": "...", "errMsg": "..."}
        sys.exit(f"KOSIS returned an error object: {json.dumps(raw, ensure_ascii=False)[:300]}")
    if not raw:
        sys.exit("KOSIS returned no rows.")


def describe(raw, source):
    """Say what the response actually holds, so the config is checked against
    the publisher's own answer and not against anyone's memory."""
    check_rows(raw)
    f = source["fields"]
    lines = [f"Rows: {len(raw)}", f"Fields in a row: {', '.join(sorted(raw[0]))}"]
    for k in ("TBL_NM", "C1_OBJ_NM", "C2_OBJ_NM", "C3_OBJ_NM"):
        vals = sorted({str(r[k]) for r in raw if r.get(k)})
        if vals:
            lines.append(f"{k}: {', '.join(vals)}")
    items = sorted({(str(r.get(f['item_id'])), str(r.get(f['item'])), str(r.get(f['unit']))) for r in raw})
    lines.append("Items (id, name, unit): " + "; ".join(" / ".join(i) for i in items))
    lines.append("Periods: " + ", ".join(sorted({str(r.get(f['period'])) for r in raw})))
    for role in ("origin", "destination"):
        names = sorted({str(r.get(f[role])) for r in raw})
        unknown = [n for n in names if region_key(n) is None]
        lines.append(f"{role} ({f[role]}): {len(names)} names, not provinces: {', '.join(unknown) or 'none'}")
    return "\n".join(lines)


def normalise(raw, source):
    """Turn KOSIS rows into {meta, flows}. Rows that are not region to region
    (national totals, unknown names) are counted and reported, not guessed at."""
    check_rows(raw)
    f = source["fields"]
    items = {str(r.get(f["item_id"])): str(r.get(f["item"])) for r in raw}
    want = source.get("item")
    if want is not None:
        if str(want) not in items:
            sys.exit(f"Configured item {want!r} is not in the response. Items: {items}")
        raw = [r for r in raw if str(r.get(f["item_id"])) == str(want)]
    elif len(items) > 1:
        sys.exit(f"The table holds {len(items)} items: {json.dumps(items, ensure_ascii=False)}. "
                 "Set 'item' in sources.json to the one to map.")
    item_name = items[str(want)] if want is not None else next(iter(items.values()))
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
    flows, merged_note = resolve_merged(flows)
    return {
        "meta": {
            "title": source["title"],
            "publisher": source["publisher"],
            "request": public_url(source),
            "table": next((r.get("TBL_NM") for r in raw if r.get("TBL_NM")), None),
            "item": item_name,
            "period": next(iter(periods), None),
            "unit": next(iter(units), None),
            "retrieved_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "rows_read": len(raw),
            "rows_skipped": skipped,
            "regions_merged": merged_note,
            "status": source.get("status", ""),
        },
        "flows": [{"from": o, "to": d, "count": c} for (o, d), c in sorted(flows.items())],
    }


def resolve_merged(flows):
    """A publisher lists both a merged region and its former parts, with zeros
    in whichever does not apply to the period. Keep the side that holds the
    numbers. If both hold numbers the run stops, because adding them would
    count people twice."""
    notes = {}
    for key, (_ko, _en, _al, parts, since) in MERGED.items():
        def total(keys):
            return sum(abs(c) for (o, d), c in flows.items() if o in keys or d in keys)
        seen = lambda keys: any(o in keys or d in keys for (o, d) in flows)  # noqa: E731
        whole, pieces = total({key}), total(set(parts))
        if whole and pieces:
            sys.exit(f"Both {key} and its parts {parts} hold non-zero values. Refusing to double count.")
        drop = set(parts) if whole else {key}
        if seen(drop) and seen({key} if whole else set(parts)):
            notes[key] = (f"reported as one region (merged {since}); empty rows for {', '.join(parts)} dropped"
                          if whole else f"reported as separate parts; empty rows for {key} dropped")
        flows = {(o, d): c for (o, d), c in flows.items() if o not in drop and d not in drop}
    return flows, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("--from-file", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--describe-only", action="store_true", help="print what the response holds and stop")
    args = ap.parse_args()
    source = load_source(args.source)
    if args.from_file:
        raw = json.loads(args.from_file.read_text("utf-8"))
    else:
        raw = fetch(source)
        # Keep the publisher's answer as received. It holds no key.
        raw_out = ROOT / source["raw_output"]
        raw_out.parent.mkdir(parents=True, exist_ok=True)
        raw_out.write_text(json.dumps(raw, ensure_ascii=False, indent=1) + "\n", "utf-8")
        print(f"Saved raw response to {raw_out}")
    print(describe(raw, source))
    if args.describe_only:
        return
    data = normalise(raw, source)
    out = args.out or ROOT / source["output"]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"Wrote {len(data['flows'])} flows for period {data['meta']['period']} to {out}")
    if data["meta"]["rows_skipped"]:
        print("Skipped rows:", json.dumps(data["meta"]["rows_skipped"], ensure_ascii=False))


if __name__ == "__main__":
    main()
