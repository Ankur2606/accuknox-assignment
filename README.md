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
Fetches student test scores over HTTP, computes the average per subject and overall, and saves a bar chart (`scores/sample_output.png`).
Assumption: no standard public "student scores" JSON API exists, so the program fetches the public "Students Performance in Exams" dataset (1000 students, math, reading, writing) from GitHub raw, with a second mirror as fallback. It parses CSV or a JSON list, so a real JSON API can be passed with `--url`. Blank, non numeric and out of range (0 to 100) values are dropped before averaging.
Result on the full dataset: math 66.09, reading 69.17, writing 68.05, overall 67.77.

## 3. CSV import to a database (`csv_import/`)
Reads `name,email` rows from a CSV, validates them (non empty name, email format), inserts into SQLite with a UNIQUE email constraint, and prints `inserted / duplicates_skipped / invalid_rows`. Handles a UTF-8 BOM and column name case.

## Assumptions
- SQLite files are created in the current directory.
- Emails are compared case-insensitively (stored lower case).
- Python 3.10 or newer.
