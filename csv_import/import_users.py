"""Task 3: read users from a CSV file and insert them into SQLite.

Validates rows (non empty name, simple email check), skips duplicates by
email, and reports inserted/skipped counts. Safe to re-run.

Usage: python csv_import/import_users.py users.csv --db users.db
"""
import argparse
import csv
import re
import sqlite3
import sys

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
)
"""


def read_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fields = {(h or "").strip().lower() for h in reader.fieldnames or []}
        if not {"name", "email"} <= fields:
            raise ValueError("CSV must have 'name' and 'email' columns")
        for row in reader:
            yield {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}


def import_users(csv_path, db_path):
    conn = sqlite3.connect(db_path)
    conn.execute(SCHEMA)
    inserted = skipped = invalid = 0
    with conn:
        for row in read_rows(csv_path):
            name, email = row.get("name", ""), row.get("email", "").lower()
            if not name or not EMAIL_RE.match(email):
                invalid += 1
                continue
            cur = conn.execute(
                "INSERT OR IGNORE INTO users (name, email) VALUES (?, ?)", (name, email))
            if cur.rowcount:
                inserted += 1
            else:
                skipped += 1
    conn.close()
    return inserted, skipped, invalid


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("csv_file")
    p.add_argument("--db", default="users.db")
    args = p.parse_args(argv)
    try:
        ins, skip, bad = import_users(args.csv_file, args.db)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"inserted={ins} duplicates_skipped={skip} invalid_rows={bad}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
