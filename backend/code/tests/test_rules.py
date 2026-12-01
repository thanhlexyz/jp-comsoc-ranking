import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from build_site_data import classify, is_workshop
from common import min_pages, page_count
from match_venues import counted


def paper(stream, venue="X", toc="db/conf/x/x2024"):
    return {"streams": [stream], "venue": venue, "toc": toc}


class Rules(unittest.TestCase):
    def test_counted(self):
        base = {"kind": "conference", "title": "Some Conference", "core_rank": "", "csrankings": "", "sjr_quartile": ""}
        self.assertEqual(counted({**base, "core_rank": "B", "core_field": "4606"}), "yes")
        self.assertEqual(counted({**base, "core_rank": "B", "core_field": "4602"}), "no")
        self.assertEqual(counted({**base, "core_rank": "C"}), "no")
        self.assertEqual(counted({**base, "csrankings": "mobicom"}), "yes")
        self.assertEqual(counted({**base, "title": "Workshop on Y", "csrankings": "mobicom"}), "no")
        self.assertEqual(counted({**base, "kind": "journal", "sjr_quartile": "Q1"}), "yes")
        self.assertEqual(counted({**base, "kind": "journal", "sjr_quartile": "Q2"}), "no")

    def test_workshops(self):
        self.assertTrue(is_workshop(paper("conf/icc", "ICC Workshops")))
        self.assertTrue(is_workshop(paper("conf/globecom", "GLOBECOM", "conf/globecom/globecom2023w")))
        self.assertFalse(is_workshop(paper("conf/vtc", "VTC Fall", "conf/vtc/vtc2024f")))
        self.assertTrue(is_workshop(paper("conf/aina", "AINA", "conf/aina/ainaw2016")))
        self.assertFalse(is_workshop(paper("conf/www", "WWW", "conf/www/www2024")))
        self.assertTrue(is_workshop(paper("conf/huc", "UbiComp", "conf/huc/ubicomp2013ap")))

    def test_pages(self):
        self.assertEqual(page_count("1904-1905"), 2)
        self.assertEqual(min_pages("conf/infocom", 2026), 10)
        self.assertEqual(min_pages("conf/infocom", 2015), 9)
        self.assertEqual(min_pages("conf/vtc", 2020), 4)

    def test_classify(self):
        v = {"conf/vtc": {"kind": "conference", "counted": "yes", "csrankings": "", "title": "VTC", "core_rank": "B"},
             "conf/infocom": {"kind": "conference", "counted": "yes", "csrankings": "", "title": "INFOCOM", "core_rank": "A*"}}
        p = lambda s, v_, toc, pages, title="T", y=2026: {**paper(s, v_, toc), "pages": pages, "title": title, "year": y}
        self.assertEqual(classify(paper("journals/corr"), v, set())[0], None)
        self.assertIsNotNone(classify(p("conf/vtc", "VTC Fall", "conf/vtc/vtc2024f", "1-5"), v, set())[0])
        self.assertIsNone(classify(p("conf/infocom", "INFOCOM", "conf/infocom/infocom2026", "1-6"), v, set())[0])
        self.assertIsNotNone(classify(p("conf/infocom", "INFOCOM", "conf/infocom/infocom2026", "1-10"), v, set())[0])
        self.assertIsNotNone(classify(p("conf/infocom", "INFOCOM", "conf/infocom/infocom2015", "343-351", y=2015), v, set())[0])
        self.assertIsNone(classify(p("conf/vtc", "VTC Fall", "conf/vtc/vtc2024f", "1-6", "Demo: X"), v, set())[0])



if __name__ == "__main__":
    unittest.main()
