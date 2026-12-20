"""Synthetic files in the layout of the Ministry of the Interior and Safety's dong-level
age tables (data.go.kr 15097972 and 15097973), checked against real downloads of
2026-11-30 on 2026-12-20. The numbers are invented."""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import older_alone_by_dong as oa  # noqa: E402

AGES = [f"{a}세{s}" for s in ("남자", "여자") for a in range(110)]
HEADER = oa.FIXED + [a for a in AGES[:110]] + ["110세이상 남자"] + [a for a in AGES[110:]] + ["110세이상 여자"]


def row(code, dong, counts, month="2026-11-30"):
    """counts: {(age, 'm'|'f'): n}"""
    cells = []
    for sex in ("m", "f"):
        cells += [counts.get((a, sex), 0) for a in range(111)]
    men, women = sum(cells[:111]), sum(cells[111:])
    return [code, month, "서울특별시", "종로구", dong, men + women, men, women] + cells


def write(rows, encoding="cp949"):
    f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding=encoding, newline="")
    csv.writer(f).writerows([HEADER] + rows)
    f.close()
    return f.name


class OlderAlone(unittest.TestCase):
    def setUp(self):
        self.single = write([row("1111064000", "이화동", {(70, "f"): 3, (85, "m"): 1, (30, "m"): 5}),
                             row("1111067000", "창신제1동", {(110, "f"): 1})])
        self.pop = write([row("1111064000", "이화동", {(70, "f"): 10, (85, "m"): 2, (30, "m"): 50}),
                          row("1111067000", "창신제1동", {(110, "f"): 4, (64, "m"): 9})])
        self.out = tempfile.NamedTemporaryFile(suffix=".json", delete=False).name

    def test_counts_and_shares(self):
        oa.main([self.single, self.pop, "--min-older", "1", "--output", self.out])
        doc = json.loads(Path(self.out).read_text(encoding="utf-8"))
        d = {x["dong"]: x for x in doc["dongs"]}
        self.assertEqual(doc["month_ending"], "2026-11-30")
        self.assertEqual((d["이화동"]["alone_65_plus"], d["이화동"]["aged_65_plus"]), (4, 12))
        self.assertEqual((d["이화동"]["alone_80_plus"], d["이화동"]["aged_80_plus"]), (1, 2))
        self.assertAlmostEqual(d["이화동"]["share_65_plus"], 0.3333)
        self.assertEqual((d["창신제1동"]["alone_65_plus"], d["창신제1동"]["aged_65_plus"]), (1, 4))  # 110+ counted, 64 not
        self.assertEqual(d["이화동"]["rank_share_65_plus"], 1)

    def test_utf8_file_is_read(self):
        single = write([row("1111064000", "이화동", {(70, "f"): 1})], encoding="utf-8-sig")
        pop = write([row("1111064000", "이화동", {(70, "f"): 2})], encoding="utf-8-sig")
        oa.main([single, pop, "--output", self.out])

    def test_row_not_adding_up_stops(self):
        r = row("1111064000", "이화동", {(70, "f"): 3})
        r[5] += 1
        with self.assertRaises(SystemExit):
            oa.parse(write([r]))

    def test_different_dongs_stop(self):
        other = write([row("1111064000", "이화동", {(70, "f"): 10})])
        with self.assertRaises(SystemExit):
            oa.combine(oa.parse(self.single), oa.parse(other))

    def test_different_months_stop(self):
        pop = write([row("1111064000", "이화동", {(70, "f"): 10}, "2026-10-31"),
                     row("1111067000", "창신제1동", {(110, "f"): 4})])
        with self.assertRaises(SystemExit):
            oa.combine(oa.parse(self.single), oa.parse(pop))

    def test_more_alone_than_residents_stops(self):
        pop = write([row("1111064000", "이화동", {(70, "f"): 1, (85, "m"): 2}),
                     row("1111067000", "창신제1동", {(110, "f"): 4})])
        with self.assertRaises(SystemExit):
            oa.combine(oa.parse(self.single), oa.parse(pop))


if __name__ == "__main__":
    unittest.main()
