"""Count older people registered as living alone in every dong, and their share of
all older residents, from two Ministry of the Interior and Safety files on data.go.kr.

Usage:
    python pipeline/older_alone_by_dong.py ONE_PERSON.csv POPULATION.csv [--top 15]

ONE_PERSON.csv  행정안전부_지역별(행정동) 성별 연령별 주민등록 1인세대수   (data.go.kr 15097973)
POPULATION.csv  행정안전부_지역별(행정동) 성별 연령별 주민등록 인구수     (data.go.kr 15097972)

Both files have one row per administrative dong (읍면동) and one column per year of
age and sex. The run checks that every row's ages add up to its total, that both
files cover the same dongs and month, and that no dong has more older people living
alone than older people; it stops on any failure. Nothing is guessed.

Read the result with care: the register counts address registrations (세대), not
households. Registering separately is common, so it overstates living alone.
"""

import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "data" / "people" / "older-alone-by-dong.json"
AGE = re.compile(r"^(\d+)세(이상)?\s*(남자|여자)$")
FIXED = ["행정기관코드", "기준연월", "시도명", "시군구명", "읍면동명", "계", "남자", "여자"]


def read_rows(path):
    data = Path(path).read_bytes()
    for enc in ("utf-8-sig", "cp949"):
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        sys.exit(f"{path}: could not read as UTF-8 or CP949.")
    rows = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
    if len(rows) < 2:
        sys.exit(f"{path}: no data rows.")
    return rows


def parse(path):
    """Return {dong code: {"sido", "sgg", "dong", "month", "total", "ages": {age: count}}}."""
    rows = read_rows(path)
    header = [h.strip() for h in rows[0]]
    if header[:8] != FIXED:
        sys.exit(f"{path}: unexpected first columns {header[:8]}; expected {FIXED}.")
    ages = []
    for i, h in enumerate(header[8:], start=8):
        m = AGE.match(h)
        if not m:
            sys.exit(f"{path}: column {i} '{h}' is not an age-and-sex column.")
        ages.append((i, int(m.group(1))))
    out = {}
    for n, r in enumerate(rows[1:], start=2):
        num = lambda i: int(r[i].replace(",", "").strip() or 0)  # noqa: E731
        total, men, women = num(5), num(6), num(7)
        by_age = {}
        for i, a in ages:
            by_age[a] = by_age.get(a, 0) + num(i)
        if sum(by_age.values()) != total or men + women != total:
            sys.exit(f"{path} line {n} ({r[4]}): ages or sexes do not add up to the total {total}.")
        code = r[0].strip()
        if code in out:
            sys.exit(f"{path}: dong code {code} appears twice.")
        out[code] = {"sido": r[2].strip(), "sgg": r[3].strip(), "dong": r[4].strip(),
                     "month": r[1].strip(), "total": total, "ages": by_age}
    return out


def older(ages, from_age):
    return sum(c for a, c in ages.items() if a >= from_age)


def combine(single, population):
    if set(single) != set(population):
        only_a = sorted(set(single) - set(population))[:5]
        only_b = sorted(set(population) - set(single))[:5]
        sys.exit(f"The files cover different dongs (only in one-person file: {only_a}; only in population file: {only_b}).")
    months = {d["month"] for d in single.values()} | {d["month"] for d in population.values()}
    if len(months) != 1:
        sys.exit(f"The files are for different months: {sorted(months)}.")
    out = []
    for code, s in single.items():
        p = population[code]
        rec = {"code": code, "sido": s["sido"], "sgg": s["sgg"], "dong": s["dong"],
               "population": p["total"],
               "aged_65_plus": older(p["ages"], 65), "aged_80_plus": older(p["ages"], 80),
               "alone_65_plus": older(s["ages"], 65), "alone_80_plus": older(s["ages"], 80)}
        for k, base in (("alone_65_plus", "aged_65_plus"), ("alone_80_plus", "aged_80_plus")):
            if rec[k] > rec[base]:
                sys.exit(f"{s['dong']} ({code}): {k} {rec[k]} exceeds {base} {rec[base]}.")
        rec["share_65_plus"] = round(rec["alone_65_plus"] / rec["aged_65_plus"], 4) if rec["aged_65_plus"] else None
        rec["share_80_plus"] = round(rec["alone_80_plus"] / rec["aged_80_plus"], 4) if rec["aged_80_plus"] else None
        out.append(rec)
    out.sort(key=lambda r: r["code"])
    return out, months.pop()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("one_person_csv")
    ap.add_argument("population_csv")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--min-older", type=int, default=1000,
                    help="rank shares only for dongs with at least this many residents aged 65+")
    ap.add_argument("--output", default=str(OUTPUT))
    a = ap.parse_args(argv)

    dongs, month = combine(parse(a.one_person_csv), parse(a.population_csv))
    tot = lambda k: sum(d[k] for d in dongs)  # noqa: E731
    pct = lambda n, base: f"{n / base:.1%}" if base else "n/a"  # noqa: E731
    print(f"{len(dongs)} dongs, month ending {month}. Every row adds up; both files match.")
    for age in ("65", "80"):
        alone, base = tot(f"alone_{age}_plus"), tot(f"aged_{age}_plus")
        print(f"Aged {age}+: {base:,} residents, {alone:,} registered as living alone ({pct(alone, base)}).")
    ranked = sorted((d for d in dongs if d["aged_65_plus"] >= max(a.min_older, 1)),
                    key=lambda d: (-d["alone_65_plus"] / d["aged_65_plus"], d["code"]))
    for i, d in enumerate(ranked, start=1):
        d["rank_share_65_plus"] = i
    print(f"\nHighest share of residents aged 65+ registered as living alone "
          f"({len(ranked)} dongs with {a.min_older:,}+ aged 65+):")
    for d in ranked[:a.top]:
        print(f"{d['rank_share_65_plus']:>5}  {d['sido']} {d['sgg']} {d['dong']}: {d['alone_65_plus'] / d['aged_65_plus']:.1%} "
              f"({d['alone_65_plus']:,} of {d['aged_65_plus']:,})")

    doc = {
        "about": "Residents aged 65+ and 80+, and those registered as living alone, for every administrative dong.",
        "month_ending": month,
        "sources": [
            {"publisher": "Ministry of the Interior and Safety (행정안전부), via data.go.kr",
             "dataset": "행정안전부_지역별(행정동) 성별 연령별 주민등록 1인세대수", "id": "15097973",
             "url": "https://www.data.go.kr/data/15097973/fileData.do", "file": Path(a.one_person_csv).name},
            {"publisher": "Ministry of the Interior and Safety (행정안전부), via data.go.kr",
             "dataset": "행정안전부_지역별(행정동) 성별 연령별 주민등록 인구수", "id": "15097972",
             "url": "https://www.data.go.kr/data/15097972/fileData.do", "file": Path(a.population_csv).name},
        ],
        "definitions": {
            "alone_65_plus": "People aged 65+ who are the only member of their resident registration (1인세대).",
            "share_65_plus": "alone_65_plus / aged_65_plus.",
            "rank_share_65_plus": f"Rank by share_65_plus among dongs with at least {a.min_older} residents aged 65+.",
        },
        "limits": [
            "Registration is not residence: families register separately and people in care homes stay registered "
            "at home, so this overstates living alone. The national register count is about 1.4 times the "
            "census figure reported for 2025; see docs/data-check.md.",
            "Foreign residents are not in the resident register.",
            "The dong is the finest level published.",
        ],
        "dongs": dongs,
    }
    Path(a.output).write_text(json.dumps({k: v for k, v in doc.items() if k != "dongs"}, ensure_ascii=False, indent=1)[:-2]
                             + ',\n "dongs": [\n' + ",\n".join(json.dumps(d, ensure_ascii=False) for d in dongs)
                             + "\n ]\n}\n", encoding="utf-8")
    print(f"\nWrote {a.output}")


if __name__ == "__main__":
    main()
