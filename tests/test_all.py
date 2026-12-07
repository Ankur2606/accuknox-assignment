import os, sqlite3, sys, tempfile, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for d in ("books", "scores", "csv_import"):
    sys.path.insert(0, os.path.join(ROOT, d))

import books_app, scores_chart, import_users


class FakeResp:
    def __init__(self, payload=None, text="", ctype="application/json"):
        self._p, self.text, self.headers = payload, text, {"content-type": ctype}
    def raise_for_status(self): pass
    def json(self): return self._p


class BooksTest(unittest.TestCase):
    def test_parse_and_upsert(self):
        payload = {"docs": [
            {"key": "/works/1", "title": "A", "author_name": ["X", "Y"], "first_publish_year": 2001},
            {"key": "/works/2", "title": "B"},
            {"title": "no key"},
        ]}
        with mock.patch("requests.get", return_value=FakeResp(payload)):
            books = books_app.fetch_books("q")
        self.assertEqual(len(books), 2)
        self.assertEqual(books[0]["author"], "X, Y")
        conn = books_app.init_db(":memory:")
        books_app.store_books(conn, books)
        books_app.store_books(conn, books)
        self.assertEqual(len(books_app.read_books(conn)), 2)


class ScoresTest(unittest.TestCase):
    def test_avg_and_cleaning(self):
        recs = [{"MathScore": 80, "ScienceScore": 60, "EnglishScore": "x", "ComputerScienceScore": 90},
                {"MathScore": 100, "ScienceScore": None, "EnglishScore": 50, "ComputerScienceScore": 70},
                {"MathScore": 150, "ScienceScore": 70, "EnglishScore": 50, "ComputerScienceScore": 80}]
        sc = scores_chart.clean_scores(recs)
        av = scores_chart.averages(sc)
        self.assertEqual(av["MathScore"], 90.0)
        self.assertEqual(av["ScienceScore"], 65.0)
        self.assertEqual(av["EnglishScore"], 50.0)
        self.assertEqual(av["ComputerScienceScore"], 80.0)

    def test_pagination(self):
        pages = [
            {"num_rows_total": 3, "rows": [{"row": {"MathScore": 1}}, {"row": {"MathScore": 2}}]},
            {"num_rows_total": 3, "rows": [{"row": {"MathScore": 3}}]},
        ]
        with mock.patch("requests.get", side_effect=[FakeResp(p) for p in pages]) as get:
            records = scores_chart.fetch_records()
        self.assertEqual([r["MathScore"] for r in records], [1, 2, 3])
        self.assertEqual(get.call_args_list[1].kwargs["params"]["offset"], 2)

    def test_chart_written(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "c.png")
            scores_chart.draw_chart({"MathScore": 70, "ScienceScore": 72}, 71, out, 3)
            self.assertGreater(os.path.getsize(out), 1000)


class ImportTest(unittest.TestCase):
    def test_import_dedup_validation(self):
        with tempfile.TemporaryDirectory() as d:
            db = os.path.join(d, "u.db")
            sample = os.path.join(ROOT, "csv_import", "sample_users.csv")
            self.assertEqual(import_users.import_users(sample, db), (3, 1, 1))
            self.assertEqual(import_users.import_users(sample, db), (0, 4, 1))
            n = sqlite3.connect(db).execute("select count(*) from users").fetchone()[0]
            self.assertEqual(n, 3)

    def test_missing_columns(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "bad.csv")
            with open(p, "w") as f:
                f.write("a,b\n1,2\n")
            with self.assertRaises(ValueError):
                list(import_users.read_rows(p))


if __name__ == "__main__":
    unittest.main()
