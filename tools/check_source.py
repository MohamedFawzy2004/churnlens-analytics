"""Read-only source check. Run from any folder using standard Python 3."""
from __future__ import annotations

import csv
import hashlib
from collections import Counter
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "data" / "raw" / "Customer Churn.csv"
SHA256 = "90d5fb6bd1630cd4de4b4d28fcf8b4cb92a8f6ab7484605b0799d47386f7dbe1"


def read_source(path=SOURCE):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != SHA256:
        raise ValueError(
            f"Source file differs from the original UCI CSV. Found SHA-256 {digest}. "
            "Check the archive and file line endings before continuing."
        )
    with path.open(newline="", encoding="utf-8-sig") as f:
        header, *rows = csv.reader(f)
    if len(rows) != 3150 or len(header) != 14 or any(len(row) != 14 for row in rows):
        raise ValueError("Unexpected file shape.")
    columns = ["_".join(h.lower().split()) for h in header]
    if len(set(columns)) != len(columns):
        raise ValueError("Column name collision after normalization.")
    return columns, [tuple(row) for row in rows]


def count_complaints(columns, rows):
    complaint, churn = columns.index("complains"), columns.index("churn")
    return Counter((int(r[complaint]), int(r[churn])) for r in rows)


def main():
    names, rows = read_source()
    unique_rows = list(dict.fromkeys(rows))
    charge = names.index("charge_amount")
    print("UCI 563 | original CSV verified by SHA-256")
    print(f"{len(rows):,} rows | {len(names)} columns")
    print("Empty cells", sum(not x.strip() for row in rows for x in row))
    print("Exact repeats beyond the first copy", len(rows) - len(unique_rows))
    print("Charge codes outside 0-9", sum(not 0 <= int(r[charge]) <= 9 for r in rows))
    print("Full-cohort description. No model was trained.")
    for label, subset in [("Original", rows), ("One copy per full row", unique_rows)]:
        counts = count_complaints(names, subset)
        positives = counts[0, 1] + counts[1, 1]
        print(f"\n{label} | {len(subset):,} rows | {positives} churn cases")
        for c in [0, 1]:
            total = counts[c, 0] + counts[c, 1]
            churned = counts[c, 1]
            print(f"Complaint={c} | {churned}/{total} churned ({churned/total:.1%})"
                  f" | {churned/positives:.1%} of all churn cases")
    print("\nRepeated rows do not establish that two records belong to the same person.")


if __name__ == "__main__":
    main()
