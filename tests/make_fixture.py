"""Build a SYNTHETIC KOSIS-shaped response for tests and the demo view.

The numbers follow an obvious arithmetic pattern on purpose. They are not
statistics about Korea and must never be read as such.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
from regions import REGIONS  # noqa: E402

names = [v[0] for v in REGIONS.values()]
rows = []
for i, o in enumerate(names):
    for j, d in enumerate(names):
        rows.append({"C1_NM": o, "C2_NM": d, "DT": str(1000 * (j + 1) + 100 * (i + 1)), "PRD_DE": "2099", "UNIT_NM": "명", "ITM_ID": "T0", "ITM_NM": "synthetic movers", "TBL_NM": "SYNTHETIC"})
rows.append({"C1_NM": "전국", "C2_NM": "전국", "DT": "1", "PRD_DE": "2099", "UNIT_NM": "명", "ITM_ID": "T0", "ITM_NM": "synthetic movers", "TBL_NM": "SYNTHETIC"})
# a renamed province, to prove aliases work
rows.append({"C1_NM": "강원특별자치도", "C2_NM": "서울특별시", "DT": "5", "PRD_DE": "2099", "UNIT_NM": "명", "ITM_ID": "T0", "ITM_NM": "synthetic movers", "TBL_NM": "SYNTHETIC"})
out = ROOT / "tests" / "fixtures" / "synthetic-kosis-response.json"
out.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", "utf-8")
print(f"wrote {len(rows)} synthetic rows to {out}")
