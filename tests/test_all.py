import os, sqlite3, sys, tempfile, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for d in ("books", "scores", "csv_import"):
    sys.path.insert(0, os.path.join(ROOT, d))

import books_app, scores_chart, import_users  # noqa: E402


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
        recs = [{"math score": "80", "reading score": "60", "writing score": "x"},
                {"math score": "100", "reading score": "", "writing score": "50"},
                {"math score": "150", "reading score": "70", "writing score": "50"}]
        sc = scores_chart.clean_scores(recs)
        av = scores_chart.averages(sc)
        self.assertEqual(av["math score"], 90.0)
        self.assertEqual(av["reading score"], 65.0)
        self.assertEqual(av["writing score"], 50.0)

    def test_chart_written(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "c.png")
            scores_chart.draw_chart({"math score": 70, "reading score": 72, "writing score": 71}, 71, out, 3)
            self.assertGreater(os.path.getsize(out), 1000)

    def test_csv_parse(self):
        r = FakeResp(text="math score\n5\n", ctype="text/plain")
        self.assertEqual(scores_chart.parse_records(r), [{"math score": "5"}])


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
            p = os.path.join(d, "bad.csv"); open(p, "w").write("a,b\n1,2\n")
            with self.assertRaises(ValueError):
                list(import_users.read_rows(p))


if __name__ == "__main__":
    unittest.main()
