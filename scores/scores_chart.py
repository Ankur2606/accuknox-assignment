import argparse
import sys

import requests

API_URL = "https://datasets-server.huggingface.co/rows"
DATASET = "albegmiabdullah/Students_Performance"
PAGE_SIZE = 100
SUBJECTS = ["MathScore", "ScienceScore", "EnglishScore", "ComputerScienceScore"]


def fetch_records(dataset=DATASET, timeout=20):
    records = []
    offset = 0
    total = None
    # the API gives at most 100 rows per call, so keep asking until we have all of them
    while total is None or offset < total:
        resp = requests.get(
            API_URL,
            params={"dataset": dataset, "config": "default", "split": "train",
                    "offset": offset, "length": PAGE_SIZE},
            timeout=timeout,
        )
        resp.raise_for_status()
        data = resp.json()
        total = data["num_rows_total"]
        rows = data.get("rows", [])
        if not rows:
            break
        records.extend(item["row"] for item in rows)
        offset += len(rows)
    return records


def clean_scores(records, subjects=SUBJECTS):
    out = {s: [] for s in subjects}
    for rec in records:
        for s in subjects:
            try:
                value = float(rec[s])
            except (KeyError, TypeError, ValueError):
                continue
            # scores are out of 100, ignore anything outside that
            if 0 <= value <= 100:
                out[s].append(value)
    return out


def averages(scores):
    return {s: sum(v) / len(v) for s, v in scores.items() if v}


def overall_average(scores):
    all_values = [x for v in scores.values() for x in v]
    if not all_values:
        raise ValueError("no valid scores")
    return sum(all_values) / len(all_values)


def draw_chart(avgs, overall, out_path, n_students):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels = [s.replace("Score", "") for s in avgs]
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    bars = ax.bar(labels, list(avgs.values()), color=["#4c78a8", "#f58518", "#54a24b", "#b279a2"][:len(avgs)])
    ax.axhline(overall, color="grey", linestyle="--", label=f"Overall {overall:.1f}")
    for bar, v in zip(bars, avgs.values()):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.8, f"{v:.1f}", ha="center")
    ax.set_ylim(0, 100)
    ax.set_ylabel("Average score (out of 100)")
    ax.set_title(f"Average test score by subject ({n_students} students)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main(argv=None):
    p = argparse.ArgumentParser(description="Fetch student scores from the Hugging Face API, average them and draw a bar chart")
    p.add_argument("--dataset", default=DATASET)
    p.add_argument("--out", default="scores.png")
    args = p.parse_args(argv)
    try:
        records = fetch_records(args.dataset)
    except requests.RequestException as exc:
        print(f"API request failed: {exc}", file=sys.stderr)
        return 1
    scores = clean_scores(records)
    avgs = averages(scores)
    overall = overall_average(scores)
    for s, v in avgs.items():
        print(f"{s:22} average = {v:.2f}")
    print(f"{'overall':22} average = {overall:.2f}")
    draw_chart(avgs, overall, args.out, len(records))
    print(f"Chart saved to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
