# AccuKnox AI Security Engineer Trainee: Problem Statement 1 (coding tasks)

Three small Python programs. Each one runs from the command line, has a unit test, and was run against the live internet (no mock data in the programs themselves).

```
pip install -r requirements.txt
python -m unittest discover -s tests -v

python books/books_app.py --query "python programming" --limit 20   # task 1
python scores/scores_chart.py --out scores.png                      # task 2
python csv_import/import_users.py csv_import/sample_users.csv       # task 3
```

## 1. API data retrieval and storage (`books/`)
Fetches books from the Open Library search API (title, author, first publish year), stores them in SQLite (`books.db`), and prints them as a table. Rows are upserted on the Open Library work key, so re-running does not duplicate. Records without a title or key are skipped. Network errors exit with code 1 and a message.

## 2. Data processing and visualization (`scores/`)
Fetches student test scores from the Hugging Face datasets server API (`datasets-server.huggingface.co/rows`), which returns dataset rows as JSON. The API gives at most 100 rows per call, so the program pages through with offset and length until it has all 500 students. It averages math, science, English and computer science scores per subject and overall, and saves a bar chart (`scores/sample_output.png`). Scores outside 0 to 100, blanks and non numeric values are dropped before averaging. Network errors exit with code 1 and a message.
Assumption: no company runs a "student scores" API as a product, so this uses a public student performance dataset (`albegmiabdullah/Students_Performance`) served through a real JSON API. Another dataset with the same score columns can be passed with `--dataset`.

## 3. CSV import to a database (`csv_import/`)
Reads `name,email` rows from a CSV, validates them (non empty name, email format), inserts into SQLite with a UNIQUE email constraint, and prints `inserted / duplicates_skipped / invalid_rows`. Handles a UTF-8 BOM and column name case.

## Assumptions
- SQLite files are created in the current directory.
- Emails are compared case-insensitively (stored lower case).
- Python 3.10 or newer.
