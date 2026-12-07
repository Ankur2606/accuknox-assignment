"""Task 1: fetch books from a public REST API, store in SQLite, display them.

API: Open Library search (https://openlibrary.org/dev/docs/api/search), no key needed.
Each run upserts by Open Library work key, so re-running never duplicates rows.

Usage: python books/books_app.py --query "python programming" --limit 20
"""
import argparse
import sqlite3
import sys

import requests

API_URL = "https://openlibrary.org/search.json"
SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    work_key TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    author TEXT,
    publication_year INTEGER
)
"""


def fetch_books(query, limit=20, session=None, timeout=20):
    """Return a list of dicts {work_key, title, author, publication_year}."""
    http = session or requests
    resp = http.get(
        API_URL,
        params={"q": query, "limit": limit,
                "fields": "key,title,author_name,first_publish_year"},
        timeout=timeout,
    )
    resp.raise_for_status()
    books = []
    for doc in resp.json().get("docs", []):
        if not doc.get("title") or not doc.get("key"):
            continue  # skip malformed records
        authors = doc.get("author_name") or []
        books.append({
            "work_key": doc["key"],
            "title": doc["title"],
            "author": ", ".join(authors) if authors else None,
            "publication_year": doc.get("first_publish_year"),
        })
    return books


def init_db(path):
    conn = sqlite3.connect(path)
    conn.execute(SCHEMA)
    return conn


def store_books(conn, books):
    with conn:
        conn.executemany(
            """INSERT INTO books (work_key, title, author, publication_year)
               VALUES (:work_key, :title, :author, :publication_year)
               ON CONFLICT(work_key) DO UPDATE SET
                 title=excluded.title, author=excluded.author,
                 publication_year=excluded.publication_year""",
            books,
        )
    return len(books)


def read_books(conn):
    return conn.execute(
        "SELECT title, author, publication_year FROM books ORDER BY publication_year, title"
    ).fetchall()


def format_table(rows):
    if not rows:
        return "No books stored."
    lines = [f"{'Title':45} {'Author':30} Year", "-" * 85]
    for title, author, year in rows:
        lines.append(f"{title[:44]:45} {(author or 'Unknown')[:29]:30} {year or '-'}")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--query", default="python programming")
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--db", default="books.db")
    args = p.parse_args(argv)
    try:
        books = fetch_books(args.query, args.limit)
    except requests.RequestException as exc:
        print(f"API request failed: {exc}", file=sys.stderr)
        return 1
    conn = init_db(args.db)
    n = store_books(conn, books)
    print(f"Fetched and stored {n} books in {args.db}\n")
    print(format_table(read_books(conn)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
