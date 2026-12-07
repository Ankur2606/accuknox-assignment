"""Task 2: fetch student test scores over HTTP, compute averages, draw a bar chart.

Assumption (documented as the brief allows): there is no standard public
"student scores" JSON API, so the data is the public "Students Performance in
Exams" dataset (1000 students, math/reading/writing, 0-100) fetched live over HTTP
from raw.githubusercontent.com. A second mirror is tried if the first fails.
The loader accepts both CSV and JSON-list responses, so a real JSON API can be
swapped in with --url.

Usage: python scores/scores_chart.py --out scores.png
"""
import argparse
import csv
import io
import sys

import requests

DEFAULT_URLS = [
    "https://raw.githubusercontent.com/angelgardt/wlm2023/master/data/hw8/StudentsPerformance.csv",
    "https://www.cs.iusb.edu/%7Edanav/teach/c463/StudentsPerformance.csv",
]
SUBJECTS = ["math score", "reading score", "writing score"]


def fetch_records(urls, timeout=20):
    last = None
    for url in urls:
        try:
            resp = requests.get(url, timeout=timeout)
            resp.raise_for_status()
            return parse_records(resp)
        except (requests.RequestException, ValueError) as exc:
            last = exc
    raise RuntimeError(f"All sources failed: {last}")


def parse_records(resp):
    ctype = resp.headers.get("content-type", "")
    text = resp.text
    if "json" in ctype or text.lstrip().startswith(("[", "{")):
        data = resp.json()
        return data if isinstance(data, list) else data.get("data", [])
    return list(csv.DictReader(io.StringIO(text)))


def clean_scores(records, subjects=SUBJECTS):
    """Return {subject: [float,...]}, dropping blanks and out of range values."""
    out = {s: [] for s in subjects}
    for rec in records:
        for s in subjects:
            try:
                v = float(rec[s])
            except (KeyError, TypeError, ValueError):
                continue
            if 0 <= v <= 100:
                out[s].append(v)
    return out


def averages(scores):
    return {s: sum(v) / len(v) for s, v in scores.items() if v}


def overall_average(scores):
    allv = [x for v in scores.values() for x in v]
    if not allv:
        raise ValueError("no valid scores")
    return sum(allv) / len(allv)


def draw_chart(avgs, overall, out_path, n_students):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels = [s.replace(" score", "").title() for s in avgs]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    bars = ax.bar(labels, list(avgs.values()), color=["#4c78a8", "#f58518", "#54a24b"])
    ax.axhline(overall, color="grey", linestyle="--", label=f"Overall {overall:.1f}")
    for b, v in zip(bars, avgs.values()):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.8, f"{v:.1f}", ha="center")
    ax.set_ylim(0, 100)
    ax.set_ylabel("Average score (out of 100)")
    ax.set_title(f"Average test score by subject ({n_students} students)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--url", action="append", help="data URL (CSV or JSON list); repeatable")
    p.add_argument("--out", default="scores.png")
    args = p.parse_args(argv)
    try:
        records = fetch_records(args.url or DEFAULT_URLS)
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1
    scores = clean_scores(records)
    avgs = averages(scores)
    overall = overall_average(scores)
    for s, v in avgs.items():
        print(f"{s:15} average = {v:.2f}")
    print(f"{'overall':15} average = {overall:.2f}")
    draw_chart(avgs, overall, args.out, len(records))
    print(f"Chart saved to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
