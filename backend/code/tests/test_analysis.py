import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis import origin_of, percent
from build_site_data import rank_of
from common import SITE_DATA
from weights import weight_of


class Analysis(unittest.TestCase):
    def test_percent(self):
        self.assertEqual(percent([5, 3, 1, 0], 5), 25)
        self.assertEqual(percent([5, 3, 1, 0], 1), 75)
        self.assertIsNone(percent([5, 3], 0))

    def test_origin(self):
        self.assertEqual(origin_of("Takeshi Matsumura", {})[0], "Japan")
        self.assertEqual(origin_of("Jun-ichi Takada", {})[0], "Japan")
        self.assertEqual(origin_of("Kien Nguyen", {})[0], "Vietnam")
        self.assertEqual(origin_of("Zhi Liu", {})[0], "China")
        self.assertEqual(origin_of("Suyong Eum", {})[0], "Other")
        self.assertEqual(origin_of("Kien Nguyen", {"kien nguyen": "Other"})[0], "Other")

    def test_rank(self):
        self.assertEqual(rank_of("Associate Professor (KAKEN: 准教授)"), "Associate Professor")
        self.assertEqual(rank_of("Professor/Professor Emeritus/Research Fellow"), "Emeritus Professor")
        self.assertEqual(rank_of("Researcher"), "Researcher")
        self.assertEqual(rank_of("unknown (to confirm)"), "Researcher")

    def test_weight(self):
        self.assertEqual(weight_of(0.2), 1.0)
        self.assertEqual(weight_of(0.1), 1.0)
        self.assertEqual(weight_of(0.4), 0.5)

    def test_lab_tables_add_up(self):
        path = SITE_DATA / "institutions.json"
        if not path.exists():
            self.skipTest("build first")
        for i in json.loads(path.read_text()):
            self.assertAlmostEqual(sum(l["score"] for l in i["lab_table"]), i["score"], delta=0.05 * max(1, len(i["lab_table"])), msg=i["key"])


if __name__ == "__main__":
    unittest.main()
