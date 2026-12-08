"""Read a table downloaded by hand from the KOSIS website (CSV) and write the
same flow file the API fetch writes.

Usage:
    python pipeline/import_kosis_csv.py kosis_migration_od downloaded.csv
    python pipeline/import_kosis_csv.py kosis_migration_od downloaded.csv --period 2025 --item 이동자수

Two layouts are understood, because KOSIS lets the reader choose:

  wide:  전출지별, 전입지별, 2024, 2024, 2025, ...      <- periods across the top
         (blank),  (blank),  이동자수, 순이동, ...      <- optional second header row of items
  long:  one row per value, with columns for origin, destination, period,
         item and value.

Anything the file does not make clear stops the run with a message. Nothing is guessed.
"""

import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_kosis  # noqa: E402

PERIOD = re.compile(r"^\s*(\d{4})(\s*년)?(\.\s*\d{1,2}(\s*월)?)?(\s*p\)?)?\s*$")
LONG_HEADERS = {"period": ("시점", "period"), "value": ("데이터", "value", "값"), "item": ("항목", "item"), "unit": ("단위", "unit")}


def read_table(path):
    data = Path(path).read_bytes()
    for enc in ("utf-8-sig", "cp949"):
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        sys.exit("Could not read the file as UTF-8 or CP949 (the two encodings KOSIS uses).")
    rows = [[c.strip() for c in r] for r in csv.reader(io.StringIO(text))]
    rows = [r for r in rows if any(r)]
    if len(rows) < 2:
        sys.exit("The file has no data rows.")
    return rows, enc


def split_item(label):
    """'이동자수 (명)' -> ('이동자수', '명')"""
    m = re.match(r"^(.*?)\s*[\(\[]([^()\[\]]+)[\)\]]\s*$", label)
    return (m.group(1).strip(), m.group(2).strip()) if m else (label.strip(), None)


def find(header, words):
    for i, h in enumerate(header):
        if any(w in h.lower() for w in words):
            return i
    return None


def od_columns(header, candidates):
    """Which column is origin and which is destination. KOSIS names them
    전출지 (moved out of) and 전입지 (moved into)."""
    o = next((i for i in candidates if "전출" in header[i] or "origin" in header[i].lower()), None)
    d = next((i for i in candidates if "전입" in header[i] or "destination" in header[i].lower()), None)
    if o is None or d is None:
        sys.exit("Cannot tell origin from destination. Expected column headers containing "
                 f"전출 and 전입, found: {[header[i] for i in candidates]}")
    return o, d


def to_rows(table):
    header = table[0]
    period_cols = [i for i, h in enumerate(header) if PERIOD.match(h)]
    if period_cols:  # wide
        class_cols = [i for i in range(len(header)) if i < period_cols[0]]
        o, d = od_columns(header, class_cols)
        body, items = table[1:], {}
        # KOSIS repeats the classification headers on the item row; some exports leave them blank.
        if all(table[1][i] in ("", header[i]) for i in class_cols if i < len(table[1])):
            items, body = {i: table[1][i] for i in period_cols if i < len(table[1])}, table[2:]
        out, last = [], {}
        for r in body:
            r = r + [""] * (len(header) - len(r))
            for i in class_cols:  # merged cells come through blank: carry the value down
                last[i] = r[i] or last.get(i, "")
            for i in period_cols:
                name, unit = split_item(items.get(i, ""))
                out.append({"C1_NM": last[o], "C2_NM": last[d], "DT": r[i], "PRD_DE": PERIOD.match(header[i]).group(0).strip(),
                            "ITM_NM": name or "(unnamed)", "ITM_ID": name or "(unnamed)", "UNIT_NM": unit})
        return out, "wide"
    cols = {k: find(header, w) for k, w in LONG_HEADERS.items()}
    if cols["period"] is None or cols["value"] is None:
        sys.exit(f"Unrecognised layout. Header row: {header}")
    used = {v for v in cols.values() if v is not None}
    o, d = od_columns(header, [i for i in range(len(header)) if i not in used])
    out = []
    for r in table[1:]:
        r = r + [""] * (len(header) - len(r))
        name = r[cols["item"]] if cols["item"] is not None else "(unnamed)"
        out.append({"C1_NM": r[o], "C2_NM": r[d], "DT": r[cols["value"]], "PRD_DE": r[cols["period"]],
                    "ITM_NM": name, "ITM_ID": name, "UNIT_NM": r[cols["unit"]] if cols["unit"] is not None else None})
    return out, "long"


def check_totals(rows, data, source):
    """If the file carries its own national rows (전국 as origin), the flows we
    kept must add up to them for every destination. A mismatch stops the run."""
    want = source.get("item")
    stated = {}
    for r in rows:
        if r["C1_NM"] == "전국" and (want is None or r["ITM_ID"] == want):
            k = fetch_kosis.region_key(r["C2_NM"])
            if k:
                stated[k] = float(str(r["DT"]).replace(",", ""))
    if not stated:
        return "No national rows in the file, so totals could not be cross-checked."
    got = {}
    for f in data["flows"]:
        got[f["to"]] = got.get(f["to"], 0) + f["count"]
    bad = {k: (got[k], stated[k]) for k in got if abs(got[k] - stated.get(k, float("nan"))) > 0.5 or k not in stated}
    if bad:
        sys.exit(f"Flows do not add up to the file's own national rows (ours, theirs): {bad}")
    return f"Cross-check passed: arrivals for all {len(got)} regions equal the file's own national rows."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("csv_file", type=Path)
    ap.add_argument("--period", help="which period to map; default is the latest in the file")
    ap.add_argument("--item", help="which measure to map, by name, if the file holds several")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()

    source = dict(fetch_kosis.load_source(args.source))
    table, enc = read_table(args.csv_file)
    rows, layout = to_rows(table)
    print(f"Read {args.csv_file.name}: encoding {enc}, {layout} layout")
    print(fetch_kosis.describe(rows, source))

    periods = sorted({r["PRD_DE"] for r in rows})
    period = args.period or periods[-1]
    if period not in periods:
        sys.exit(f"Period {period!r} is not in the file. Periods: {periods}")
    rows = [r for r in rows if r["PRD_DE"] == period]
    if args.item:
        source["item"] = args.item

    data = fetch_kosis.normalise(rows, source)
    data["meta"]["totals_check"] = check_totals(rows, data, source)
    print(data["meta"]["totals_check"])
    data["meta"]["request"] = source.get("table_page", "")
    data["meta"]["how"] = f"Downloaded by hand from the KOSIS website as CSV ({args.csv_file.name}), not through the API."
    data["meta"]["status"] = "from a manual download"
    out = args.out or ROOT / source["output"]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"Wrote {len(data['flows'])} flows for period {period} to {out}")
    if data["meta"]["rows_skipped"]:
        print("Skipped rows:", json.dumps(data["meta"]["rows_skipped"], ensure_ascii=False))


if __name__ == "__main__":
    main()
