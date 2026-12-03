"""Unit tests for prep parsing and match picking. Run: python3 -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "prep"))
import drivein_prep as mp  # noqa: E402


class Parse(unittest.TestCase):
    def test_plex(self):
        self.assertEqual(mp.parse_title_year("Heat (1995)"), ("Heat", 1995, None))
        self.assertEqual(mp.parse_title_year("Jaws (1975) {tmdb-578}"), ("Jaws", 1975, "578"))
        self.assertEqual(mp.parse_title_year("Blade Runner 2049 (2017)"), ("Blade Runner 2049", 2017, None))
        self.assertEqual(mp.parse_title_year("1917 (2019)"), ("1917", 2019, None))

    def test_loose(self):
        self.assertEqual(mp.parse_title_year("The.Big.Lebowski.1998.1080p.BluRay"), ("The Big Lebowski", 1998, None))
        self.assertEqual(mp.parse_title_year("Casablanca"), ("Casablanca", None, None))

    def test_fold_sort(self):
        self.assertEqual(mp.fold("Amélie"), "amelie")
        self.assertEqual(mp.fold("Spider-Man: No Way Home"), "spiderman no way home")
        self.assertEqual(mp.sort_key("The Matrix"), "matrix")
        self.assertEqual(mp.sort_key("A Few Good Men"), "few good men")
        self.assertEqual(mp.letter_of(mp.sort_key("12 Angry Men")), "#")

    def test_episode(self):
        m = mp.SXXEXX.search("Firefly - S01E03 - Our Mrs. Reynolds")
        self.assertEqual((m.group("s"), m.group("e")), ("01", "03"))
        m = mp.SXXEXX.search("Show - S02E01-E02 - Two Parter")
        self.assertEqual(m.group("e2"), "02")


class Pick(unittest.TestCase):
    R = [
        {"id": 1, "title": "Heat", "release_date": "1986-07-02", "popularity": 5},
        {"id": 2, "title": "Heat", "release_date": "1995-12-15", "popularity": 50},
        {"id": 3, "title": "Heatwave", "release_date": "1995-01-01", "popularity": 2},
    ]

    def test_exact_year(self):
        r, unsure = mp.pick(self.R, "Heat", 1995, "title", "release_date")
        self.assertEqual((r["id"], unsure), (2, ""))

    def test_off_by_one_year_ok(self):
        r, unsure = mp.pick(self.R, "Heat", 1996, "title", "release_date")
        self.assertEqual((r["id"], unsure), (2, ""))

    def test_no_year_is_unsure(self):
        r, unsure = mp.pick(self.R, "Heat", None, "title", "release_date")
        self.assertEqual(r["id"], 2)
        self.assertIn("no year", unsure)

    def test_title_differs(self):
        r, unsure = mp.pick([self.R[2]], "Heat", 1995, "title", "release_date")
        self.assertIn("title differs", unsure)


class Playable(unittest.TestCase):
    def test_rules(self):
        base = {"container": "matroska,webm", "video": "h264", "height": 1080, "audio": ["aac"]}
        self.assertEqual(mp.playability(base, ".mkv"), (True, ""))
        self.assertFalse(mp.playability({**base, "audio": ["dts"]}, ".mkv")[0])
        self.assertTrue(mp.playability({**base, "audio": ["dts", "ac3"]}, ".mkv")[0])
        ok, why = mp.playability({**base, "video": "hevc"}, ".mkv")
        self.assertTrue(ok)
        self.assertIn("4K", why)
        self.assertFalse(mp.playability({**base, "container": "avi"}, ".avi")[0])


if __name__ == "__main__":
    unittest.main()
