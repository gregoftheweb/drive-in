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
        mp4 = {**base, "container": mp.MP4}
        ok, why = mp.playability({**mp4, "audio": ["opus"]}, ".mp4")      # silent on a Roku Ultra
        self.assertFalse(ok)
        self.assertIn("reencode", why)
        self.assertTrue(mp.playability({**mp4, "audio": ["opus", "aac"]}, ".mp4")[0])


class Tags(unittest.TestCase):
    def test_vocab_is_unique_and_lowercase(self):
        v = __import__("json").loads(mp.VOCAB_FILE.read_text())
        names = [t["tag"] for f in v["families"] for t in f["tags"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(all(n == n.lower() for n in names))

    def test_apply(self):
        vocab = {"heist": "crime & mystery", "feel-good": "mood"}
        items = [{"path": "Movies/Caper (1970).mp4", "search": "caper 1970"}]
        problems = []
        mp.apply_tags({"_help": "x", "Movies/Caper (1970).mp4": ["heist", "heists", "feel-good", "heist"],
                       "Movies/Gone (1980).mp4": ["heist"]}, items, vocab, problems)
        self.assertEqual(items[0]["tags"], ["heist", "feel-good"])
        self.assertIn("heist", items[0]["search"].split())
        self.assertEqual([p[1] for p in problems], ["Movies/Caper (1970).mp4", "Movies/Gone (1980).mp4"])

    def test_index(self):
        movies = [{"sort": "big heist", "year": 1990, "tags": ["heist"]}, {"sort": "zebra", "year": 2000, "tags": ["heist"]}]
        shows = [{"sort": "caper show", "year": 2005, "tags": ["heist", "feel-good"]}]
        ix = mp.tag_index(movies, shows)
        self.assertEqual(ix["heist"]["items"], [["movie", 0], ["show", 0], ["movie", 1]])
        self.assertEqual(ix["heist"]["letters"], {"B": 0, "C": 1, "Z": 2})
        self.assertEqual(ix["feel-good"]["items"], [["show", 0]])


if __name__ == "__main__":
    unittest.main()


class HomeNames(unittest.TestCase):
    """One case per naming pattern found on a real drive."""
    CASES = [
        # name                                                   title                                   start           end
        ("1947 - 1965 Grandpa Joe - 8mm Family Movies", "Grandpa Joe - 8mm Family Movies", (1947, 0, 0), (1965, 0, 0)),
        ("1970 - Lake House Movies from the 1970s",             "Lake House Movies from the 1970s",        (1970, 0, 0), None),
        ("1992 Uncle Pete - 50th Birthday at the cabin",        "Uncle Pete - 50th Birthday at the cabin", (1992, 0, 0), None),
        ("1994 - New House Tour - Converted",                    "New House Tour",                           (1994, 0, 0), None),
        ("1996 .07.16 - Camp - Ropes Course",            "Camp - Ropes Course",              (1996, 7, 16), None),
        ("1998-March-First Ultrasound",                         "First Ultrasound",                        (1998, 3, 0), None),
        ("1999 - 2001 - Sam's First Years",                    "Sam's First Years",                      (1999, 0, 0), (2001, 0, 0)),
        ("1999.02.26 - Sam and the Dog",                        "Sam and the Dog",                         (1999, 2, 26), None),
        ("2001.06-2001.07  Family Summer",               "Family Summer",                    (2001, 6, 0), (2001, 7, 0)),
        ("2002.4-2002.6  Family",                        "Family",                           (2002, 4, 0), (2002, 6, 0)),
        ("2004.01  Cabin  Sliding  Skiing-26",                   "Cabin Sliding Skiing",                     (2004, 1, 0), None),
        ("2004.7.11 - Grandma Stories",                     "Grandma Stories",                     (2004, 7, 11), None),
        ("2009.02.17-Horse Riding",                        "Horse Riding",                       (2009, 2, 17), None),
        ("2016.04.28 - Scout  Awards Dinner-pt.1",        "Scout Awards Dinner-pt.1",          (2016, 4, 28), None),
        ("Birthday At The New House-3",                   "Birthday At The New House",         (2003, 0, 0), None),
        ("Cousin's Wedding Dancing-15",                       "Cousin's Wedding Dancing",              (2015, 0, 0), None),
        ("Science Fair Interview  2017-17",                  "Science Fair Interview",               (2017, 0, 0), None),
        ("Grandma Merry Christmas (1)",                     "Grandma Merry Christmas",             None,         None),
        ("99 and a half birthday",                               "99 and a half birthday",                   None,         None),
    ]

    def test_names(self):
        for name, title, start, end in self.CASES:
            with self.subTest(name=name):
                r = mp.parse_home_name(name)
                self.assertEqual((r["title"], r["start"], r["end"]), (title, start, end))

    def test_fmt_date(self):
        self.assertEqual(mp.fmt_date((2001, 6, 0)), "2001.06")
        self.assertEqual(mp.fmt_date((1999, 2, 26)), "1999.02.26")
        self.assertEqual(mp.fmt_date((1994, 0, 0)), "1994")

    def test_short_range(self):
        self.assertEqual(mp.short_range((2001, 8, 0), (2001, 11, 0)), "2001.08–11")
        self.assertEqual(mp.short_range((2003, 12, 0), (2004, 1, 0)), "2003.12–2004.01")
        self.assertEqual(mp.short_range((1947, 0, 0), (1965, 0, 0)), "1947–1965")
        self.assertEqual(mp.short_range((1999, 2, 26), None), "1999.02.26")

    def test_container_not_extension(self):
        # an .mp4 that is really AVI with MP2 audio must be converted
        avi_in_mp4 = {"container": "avi", "video": "mpeg4", "audio": ["mp2"], "subs": [], "height": 480, "duration": 60}
        self.assertTrue(mp.needs_convert(avi_in_mp4, ".mp4"))
        hevc = {"container": "mov,mp4,m4a,3gp,3g2,mj2", "video": "hevc", "audio": ["aac"], "subs": [], "height": 1080, "duration": 60}
        self.assertTrue(mp.needs_convert(hevc, ".mov"))
        good = {"container": "mov,mp4,m4a,3gp,3g2,mj2", "video": "h264", "audio": ["aac"], "subs": [], "height": 720, "duration": 60}
        self.assertFalse(mp.needs_convert(good, ".mp4"))


class Demo(unittest.TestCase):
    """The built-in demo library (roku/demo/, from tools/demo/build.py) ships inside the app."""
    root = Path(__file__).resolve().parent.parent

    def test_library_is_complete(self):
        import json
        lib = json.loads((self.root / "roku/demo/library.json").read_text())
        self.assertTrue(lib["demo"])
        self.assertEqual(lib["schema"], mp.SCHEMA)
        vocab = mp.load_vocab()
        for m in lib["movies"]:
            self.assertTrue(m["path"].startswith("https://archive.org/download/"), m["title"])
            for kind in ("thumb", "poster", "backdrop"):
                self.assertTrue((self.root / "roku/demo" / m[kind]).is_file(), (m["title"], kind))
            self.assertTrue(set(m["tags"]) <= set(vocab), m["title"])

    def test_assemble(self):
        a = {"k": "a", "title": "Zed", "year": 2001, "sort": "zed", "added": 1, "genres": ["Comedy"], "score": 5, "tags": ["cozy"]}
        b = {"k": "b", "title": "Alpha", "year": 1999, "sort": "alpha", "added": 2, "genres": ["Comedy"], "score": 7, "tags": []}
        lib = mp.assemble([a, b], [], [], mp.load_vocab())
        self.assertEqual([m["k"] for m in lib["movies"]], ["b", "a"])
        self.assertEqual(lib["letters"]["movie"], {"A": 0, "Z": 1})
        self.assertEqual(lib["tagindex"]["cozy"]["items"], [["movie", 1]])
