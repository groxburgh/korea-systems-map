"""Run with: python -m unittest discover tests"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import fetch_kosis  # noqa: E402
from regions import REGIONS, region_key  # noqa: E402

SOURCE = fetch_kosis.load_source("kosis_migration_od")
RAW = json.loads((ROOT / "tests/fixtures/synthetic-kosis-response.json").read_text("utf-8"))


class RegionNames(unittest.TestCase):
    def test_seventeen_regions(self):
        self.assertEqual(len(REGIONS), 17)

    def test_renamed_provinces_map_to_one_key(self):
        self.assertEqual(region_key("강원도"), region_key("강원특별자치도"))
        self.assertEqual(region_key("전라북도"), region_key("전북특별자치도"))

    def test_national_total_is_not_a_region(self):
        self.assertIsNone(region_key("전국"))

    def test_map_names_all_resolve(self):
        topo = json.loads((ROOT / "data/geo/provinces-2018.topo.json").read_text("utf-8"))
        geoms = next(iter(topo["objects"].values()))["geometries"]
        keys = {region_key(g["properties"]["name"]) for g in geoms}
        self.assertEqual(keys, set(REGIONS))


class Normalise(unittest.TestCase):
    def setUp(self):
        self.data = fetch_kosis.normalise(RAW, SOURCE)

    def test_every_pair_present(self):
        self.assertEqual(len(self.data["flows"]), 17 * 17)

    def test_totals_skipped_and_reported(self):
        self.assertEqual(self.data["meta"]["rows_skipped"], {"전국 -> 전국": 1})

    def test_alias_rows_merge(self):
        f = {(x["from"], x["to"]): x["count"] for x in self.data["flows"]}
        self.assertEqual(f[("gangwon", "seoul")], 1000 * 1 + 100 * 10 + 5)

    def test_request_url_has_no_key(self):
        self.assertNotIn("apiKey", self.data["meta"]["request"])

    def test_error_object_stops(self):
        with self.assertRaises(SystemExit):
            fetch_kosis.normalise({"err": "20", "errMsg": "bad key"}, SOURCE)

    def test_two_items_stop_unless_one_is_chosen(self):
        rows = RAW + [dict(RAW[0], ITM_ID="T1", ITM_NM="other measure")]
        with self.assertRaises(SystemExit):
            fetch_kosis.normalise(rows, SOURCE)
        picked = fetch_kosis.normalise(rows, dict(SOURCE, item="T0"))
        self.assertEqual(len(picked["flows"]), 17 * 17)
        self.assertEqual(picked["meta"]["item"], "synthetic movers")

    def test_describe_names_non_provinces(self):
        self.assertIn("not provinces: 전국", fetch_kosis.describe(RAW, SOURCE))

    def test_merged_region_replaces_its_empty_parts(self):
        rows = [dict(r, DT="0") if {r["C1_NM"], r["C2_NM"]} & {"광주광역시", "전라남도"} else r for r in RAW]
        rows.append(dict(RAW[0], C1_NM="전남광주통합특별시", C2_NM="서울특별시", DT="7"))
        data = fetch_kosis.normalise(rows, SOURCE)
        keys = {k for f in data["flows"] for k in (f["from"], f["to"])}
        self.assertIn("jeonnam_gwangju", keys)
        self.assertFalse(keys & {"gwangju", "jeonnam"})
        self.assertIn("jeonnam_gwangju", data["meta"]["regions_merged"])

    def test_merged_region_and_parts_both_non_zero_stop(self):
        rows = RAW + [dict(RAW[0], C1_NM="전남광주통합특별시", C2_NM="서울특별시", DT="7")]
        with self.assertRaises(SystemExit):
            fetch_kosis.normalise(rows, SOURCE)

    def test_two_periods_stop(self):
        rows = RAW[:2] + [dict(RAW[2], PRD_DE="2098")]
        with self.assertRaises(SystemExit):
            fetch_kosis.normalise(rows, SOURCE)


if __name__ == "__main__":
    unittest.main()
