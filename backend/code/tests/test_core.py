import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import build_site_data
from common import (AREA_KEYS, FIELD_OF, FORMAL_OF, TOPIC_AREA, TOPIC_KEYS, VARIANTS, VENUES, assign_ids,
                    display_title, norm_name, not_a_paper, page_count, scholar_id, split_list)
from scan_topics import classify


class CommonTest(unittest.TestCase):
    def test_page_count(self):
        self.assertEqual(page_count("41:1-41:30"), 30)
        self.assertEqual(page_count("97-117"), 21)
        self.assertIsNone(page_count(""))
        self.assertIsNone(page_count("e12"))

    def test_norm_name(self):
        self.assertEqual(norm_name("Thomas Kürner"), "thomas kurner")

    def test_scholar_id(self):
        self.assertEqual(scholar_id("Hirokazu Sawada", 2026, "Characterization of 300 GHz Power Delay Profiles"),
                         "sawada2026characterization")

    def test_assign_ids_suffix(self):
        papers = [{"key": k, "year": 2025, "title": "Towards THz", "authors": [{"name": "Li Wang"}]} for k in ("b", "a")]
        assign_ids(papers)
        self.assertEqual(sorted(p["id"] for p in papers), ["wang2025towards", "wang2025towardsb"])

    def test_display_title(self):
        self.assertEqual(display_title("EXPERIMENTAL EVALUATION OF OFDM-BASED THZ COMMUNICATIONS IN THE 300 GHZ BAND"),
                         "Experimental Evaluation of OFDM-Based THz Communications in the 300 GHz Band")

    def test_split_list(self):
        self.assertEqual(split_list("a; b;;c "), ["a", "b", "c"])

    def test_every_venue_has_a_field(self):
        self.assertEqual({v["key"] for v in VENUES}, set(FIELD_OF))

    def test_not_a_paper(self):
        self.assertTrue(not_a_paper("ttst", "Guest Editorial: Special Issue on THz Communications"))
        self.assertTrue(not_a_paper("eucap", "Keynote on 6G THz (keynote)"))
        self.assertFalse(not_a_paper("eucap", "Characterization of 300 GHz Power Delay Profiles in Corridor Environment"))


class ClassifyTest(unittest.TestCase):
    def test_seed_and_areas(self):
        p1 = {"venue": "eucap", "title": "Characterization of 300 GHz Power Delay Profiles in Corridor Environment",
              "authors": [{"pid": "A5052554000"}]}
        d, a, t, _, _ = classify(p1, "")
        self.assertEqual((d, a, t), ("yes", "thz", "thz-channel"))

        p2 = {"venue": "vtc", "title": "Experimental Evaluation of OFDM-Based THz Communications in the 300 GHz Band using LDPC and Turbo Codes",
              "authors": [{"pid": "A5052554000"}]}
        d, a, t, _, _ = classify(p2, "")
        self.assertEqual((d, a, t), ("yes", "thz", "thz-phy"))

        p3 = {"venue": "twc", "title": "Near-Field Beamforming for Terahertz Integrated Sensing and Communications",
              "authors": [{"pid": "A1"}]}
        d, a, t, _, _ = classify(p3, "")
        self.assertEqual((d, a, t), ("yes", "thz", "thz-isac"))

        p4 = {"venue": "icc", "title": "RIS-Assisted 3D Terahertz Indoor Localization via Channel Fingerprinting",
              "authors": [{"pid": "A1"}]}
        d, a, t, _, _ = classify(p4, "")
        self.assertEqual((d, a, t), ("yes", "thz", "thz-indoor"))

        p5 = {"venue": "tcom", "title": "Deep Learning-Based Hybrid Beamforming for Terahertz UM-MIMO Systems",
              "authors": [{"pid": "A1"}]}
        d, a, t, _, _ = classify(p5, "")
        self.assertEqual((d, a, t), ("yes", "thz", "thz-aiml"))

        p6 = {"venue": "ttst", "title": "Terahertz Time-Domain Spectroscopy of Biological Cancer Tissue",
              "authors": [{"pid": "A1"}]}
        d, _, _, _, _ = classify(p6, "")
        self.assertEqual(d, "no")


class ScoreTest(unittest.TestCase):
    def test_geomean(self):
        self.assertAlmostEqual(build_site_data.geomean([0, 0, 0, 0]), 1.0)
        self.assertAlmostEqual(build_site_data.geomean([3, 0, 0, 0]), 4 ** 0.25, places=3)

    def test_score_fields_counts_each_member_share(self):
        papers = [{"venue": "ttst", "authors": [{}, {}, {}, {}], "slugs": ["a", "b"]},
                  {"venue": "jsac", "authors": [{}, {}], "slugs": ["a"]}]
        self.assertEqual(build_site_data.score_fields(papers, {"a"})["rfj"], 0.25)
        self.assertEqual(build_site_data.score_fields(papers, {"a", "b"})["rfj"], 0.5)
        self.assertEqual(build_site_data.score_fields(papers, {"a"})["commj"], 0.5)

    def test_topics_known(self):
        for a in AREA_KEYS:
            self.assertEqual(TOPIC_AREA[FORMAL_OF[a]], a)
            self.assertEqual(TOPIC_KEYS[[TOPIC_AREA[t] for t in TOPIC_KEYS].index(a)], FORMAL_OF[a])

    def test_variants(self):
        self.assertEqual(VARIANTS["all"], AREA_KEYS)
        self.assertEqual(len(VARIANTS), 2 ** len(AREA_KEYS) - 1)
        self.assertEqual(len({tuple(v) for v in VARIANTS.values()}), len(VARIANTS))
        for k, v in VARIANTS.items():
            self.assertEqual(v, [a for a in AREA_KEYS if a in v])
            if k != "all":
                self.assertEqual(k, "-".join(v))


if __name__ == "__main__":
    unittest.main()
