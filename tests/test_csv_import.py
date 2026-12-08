"""CSV layouts here are my best understanding of KOSIS downloads, built from
synthetic numbers. They are replaced by a real sample once one exists."""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import fetch_kosis  # noqa: E402
import import_kosis_csv as imp  # noqa: E402
from regions import REGIONS  # noqa: E402

NAMES = [v[0] for v in REGIONS.values()]
SOURCE = fetch_kosis.load_source("kosis_migration_od")


def write(rows, encoding):
    f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding=encoding, newline="")
    csv.writer(f).writerows(rows)
    f.close()
    return f.name


def wide():
    rows = [["전출지별", "전입지별", "2098", "2098", "2099", "2099"],
            ["", "", "이동자수 (명)", "순이동 (명)", "이동자수 (명)", "순이동 (명)"]]
    for i, o in enumerate(["전국"] + NAMES):
        for j, d in enumerate(["전국"] + NAMES):
            v = 1000 * j + 10 * i
            rows.append([o if j == 0 else "", d, v - 1, -5, f"{v:,}", -5])  # origin cell merged
    return rows


def long():
    rows = [["전출지별", "전입지별", "시점", "항목", "단위", "데이터"]]
    for i, o in enumerate(NAMES):
        for j, d in enumerate(NAMES):
            rows.append([o, d, "2099", "이동자수", "명", 1000 * (j + 1) + 10 * (i + 1)])
    return rows


class CsvImport(unittest.TestCase):
    def flows(self, rows, encoding, period="2099", item="이동자수"):
        table, _ = imp.read_table(write(rows, encoding))
        out, layout = imp.to_rows(table)
        out = [r for r in out if r["PRD_DE"] == period]
        data = fetch_kosis.normalise(out, dict(SOURCE, item=item))
        return {(f["from"], f["to"]): f["count"] for f in data["flows"]}, data, layout

    def test_wide_cp949_with_merged_cells_and_thousands_commas(self):
        f, data, layout = self.flows(wide(), "cp949")
        self.assertEqual(layout, "wide")
        self.assertEqual(len(f), 17 * 17)
        self.assertEqual(f[("seoul", "busan")], 1000 * 2 + 10 * 1)
        self.assertEqual(data["meta"]["unit"], "명")
        self.assertEqual(sum(data["meta"]["rows_skipped"].values()), 18 + 17)  # rows touching 전국

    def test_wide_picks_the_period_asked_for(self):
        f, _, _ = self.flows(wide(), "utf-8-sig", period="2098")
        self.assertEqual(f[("seoul", "busan")], 1000 * 2 + 10 * 1 - 1)

    def test_long_layout(self):
        f, _, layout = self.flows(long(), "utf-8-sig")
        self.assertEqual(layout, "long")
        self.assertEqual(f[("seoul", "busan")], 1000 * 2 + 10 * 1)

    def test_several_items_stop_unless_one_is_named(self):
        table, _ = imp.read_table(write(wide(), "cp949"))
        out, _ = imp.to_rows(table)
        with self.assertRaises(SystemExit):
            fetch_kosis.normalise([r for r in out if r["PRD_DE"] == "2099"], SOURCE)

    def test_unclear_origin_and_destination_stop(self):
        rows = wide()
        rows[0][0], rows[0][1] = "행정구역(시도)별", "행정구역(시도)별"
        table, _ = imp.read_table(write(rows, "cp949"))
        with self.assertRaises(SystemExit):
            imp.to_rows(table)


if __name__ == "__main__":
    unittest.main()
