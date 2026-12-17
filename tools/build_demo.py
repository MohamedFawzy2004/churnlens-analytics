"""Build the offline ChurnLens dashboard (demo/index.html) from outputs/results.json.

Usage (project environment active):
    python tools/build_demo.py           # write demo/index.html
    python tools/build_demo.py --check   # fail if demo/index.html is not up to date

The dashboard is one self-contained HTML file: the CSS, JavaScript and data are inlined,
so it works offline from a file:// URL and on any static host. It contains aggregates only.
The payload is built field by field from results.json (an explicit allowlist); no customer
record, prediction score or row-level value is copied. Before writing, the script checks
the invariants the dashboard relies on (group totals, confusion-matrix totals, capacity
arithmetic) and stops if any fails. The output is deterministic: no timestamps.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "outputs" / "results.json"
SRC = ROOT / "demo" / "src"
OUT = ROOT / "demo" / "index.html"
CSV_SHA256 = "90d5fb6bd1630cd4de4b4d28fcf8b4cb92a8f6ab7484605b0799d47386f7dbe1"

# Readable names for the model terms (keys exactly as stored in results.json).
TERM_LABELS = {
    "complains": ("Complaint recorded (vs none)", "binary"),
    "frequency_of_use": ("Calls made", "numeric"),
    "frequency_of_sms": ("SMS sent", "numeric"),
    "call_failure": ("Call failures", "numeric"),
    "distinct_called_numbers": ("Distinct numbers called", "numeric"),
    "subscription_length": ("Subscription length", "numeric"),
    "seconds_of_use": ("Seconds of use", "numeric"),
    "tariff_plan: contractual": ("Tariff: contractual", "category"),
    "tariff_plan: pay as you go": ("Tariff: pay as you go", "category"),
}


def group_list(table: dict) -> list[dict]:
    return [{"label": label, "customers": rec["customers"], "churned": rec["churned"],
             "lo": rec["ci95_low"], "hi": rec["ci95_high"]} for label, rec in table.items()]


def term_entry(term: str, value: float) -> dict:
    if term in TERM_LABELS:
        label, kind = TERM_LABELS[term]
    elif term.startswith("charge_amount: "):
        level = term.split(": ", 1)[1]
        label, kind = f"Charge level {level}", "charge"
    else:
        raise KeyError(f"Unknown model term: {term}")
    return {"term": term, "label": label, "kind": kind, "value": value}


def build_payload(r: dict) -> dict:
    s1, s2, s3, s4, s5 = (r[k] for k in ("stage1", "stage2", "stage3", "stage4", "stage5"))
    order = ["5%", "10%", "20%"]
    capacity = []
    for key in order:
        c = s4["capacity"][key]
        capacity.append({
            "share": int(key.rstrip("%")), "k": c["k_reviewed"], "found": c["churners_found"],
            "found_no_complaint": c["found_without_complaint"], "missed": c["churners_missed"],
            "precision": c["precision_at_k"], "precision_lo": c["precision_ci95_low"],
            "precision_hi": c["precision_ci95_high"], "recall": c["recall_at_k"],
            "random_expected": c["random_expected_hits"], "lift": c["lift"],
            "non_complainers_reviewed": c["non_complainers_reviewed"],
            "tie_crosses_cutoff": c["tie_crosses_cutoff"],
        })
    split = s4["split"]
    m = s4["metrics"]
    return {
        "source": {
            "name": "Iranian Churn", "publisher": "UCI Machine Learning Repository", "year": 2020,
            "doi": "10.24432/C5JW3Z", "url": "https://doi.org/10.24432/C5JW3Z",
            "licence": "CC BY 4.0", "licence_url": "https://creativecommons.org/licenses/by/4.0/",
            "csv_sha256": CSV_SHA256,
        },
        "dataset": {"rows": s1["rows"], "columns": s1["columns"], "churned": s1["churn_cases"],
                    "retained": s1["non_churn_cases"], "prevalence": s1["prevalence"]},
        "cleaning": {k: s2[k] for k in (
            "null_cells", "blank_cells", "unparseable_cells", "exact_repeats_beyond_first",
            "rows_in_repeated_profiles", "repeated_profiles", "charge_code_10_rows", "zero_call_rows",
            "distinct_gt_calls_rows", "failures_gt_calls_rows")},
        "features": s2["features"],
        "groups": {
            "complaint": group_list(s3["q1"]),
            "tariff": group_list(s3["q3_by_tariff"]),
            "tenure": group_list(s3["q3_by_tenure"]),
            "calls_no_complaint": group_list(s3["q2_no_complaint_call_bands"]),
        },
        "heat": [{"tariff": key.split(" | ")[0], "tenure": key.split(" | ")[1], "customers": rec["customers"],
                  "churned": rec["churned"], "lo": rec["ci95_low"], "hi": rec["ci95_high"]}
                 for key, rec in s3["q3_tariff_x_tenure"].items()],
        "sensitivity": {
            name: {"no_complaint": {"customers": v["0"]["customers"], "churned": v["0"]["churned"]},
                   "complaint": {"customers": v["1"]["customers"], "churned": v["1"]["churned"]}}
            for name, v in s2["sensitivity"].items()
        },
        "split": {k: split[k] for k in (
            "train_rows", "test_rows", "train_churners", "test_churners", "profile_groups",
            "groups_with_more_than_one_row", "mixed_label_groups", "mixed_label_rows", "group_overlap",
            "row_overlap")},
        "model": {"threshold": s4["threshold"], "baseline_accuracy": s4["baseline_accuracy"],
                  "test_prevalence": s4["test_prevalence"], "intercept": s4["intercept"],
                  "terms": [term_entry(t, v) for t, v in s4["coefficients"].items()]},
        "metrics": {k: m[k] for k in ("accuracy", "precision", "recall", "f1", "average_precision",
                                      "accuracy_ci95", "precision_ci95", "recall_ci95")},
        "confusion": {k: s4["confusion_matrix"][k] for k in ("tn", "fp", "fn", "tp")},
        "errors_by_complaint": s4["errors_by_complaint"],
        "test": {"complainers": s4["test_complainers"], "complainer_churners": s4["test_complainer_churners"],
                 "non_complainers": s4["test_non_complainers"],
                 "non_complainer_churners": s4["test_non_complainer_churners"],
                 "tied_score_rows": s4["tied_score_rows"]},
        "capacity": capacity,
        "equal_budget": s4["equal_budget"],
        "decline_check": s5["decline_check"],
    }


def check_invariants(p: dict) -> None:
    """Stop the build if the payload is internally inconsistent."""
    rows, churned = p["dataset"]["rows"], p["dataset"]["churned"]
    problems = []

    def expect(cond: bool, msg: str) -> None:
        if not cond:
            problems.append(msg)

    for name in ("complaint", "tariff", "tenure"):
        g = p["groups"][name]
        expect(sum(x["customers"] for x in g) == rows, f"{name}: customers do not sum to {rows}")
        expect(sum(x["churned"] for x in g) == churned, f"{name}: churners do not sum to {churned}")
    nc = next(x for x in p["groups"]["complaint"] if x["label"] == "No complaint")
    calls = p["groups"]["calls_no_complaint"]
    expect(sum(x["customers"] for x in calls) == nc["customers"], "call bands: customers")
    expect(sum(x["churned"] for x in calls) == nc["churned"], "call bands: churners")
    expect(sum(x["customers"] for x in p["heat"]) == rows, "heat map: customers")
    expect(sum(x["churned"] for x in p["heat"]) == churned, "heat map: churners")
    for g in [*sum(p["groups"].values(), []), *p["heat"]]:
        expect(0 <= g["lo"] <= g["churned"] / g["customers"] <= g["hi"] <= 1, f"CI order: {g}")
    expect(p["dataset"]["churned"] + p["dataset"]["retained"] == rows, "dataset totals")

    cm, split = p["confusion"], p["split"]
    test_rows, test_churners = split["test_rows"], split["test_churners"]
    expect(sum(cm.values()) == test_rows, "confusion matrix total")
    expect(cm["tp"] + cm["fn"] == test_churners, "confusion matrix churners")
    expect(split["train_rows"] + test_rows == rows, "split totals")
    for cell, parts in p["errors_by_complaint"].items():
        expect(sum(parts.values()) == cm[cell.lower()], f"errors_by_complaint {cell}")
    m = p["metrics"]
    expect(math.isclose(m["accuracy"], (cm["tp"] + cm["tn"]) / test_rows, abs_tol=1e-6), "accuracy")
    expect(math.isclose(m["precision"], cm["tp"] / (cm["tp"] + cm["fp"]), abs_tol=1e-6), "precision")
    expect(math.isclose(m["recall"], cm["tp"] / test_churners, abs_tol=1e-6), "recall")
    for name in ("accuracy", "precision", "recall"):
        lo, hi = m[f"{name}_ci95"]
        expect(0 <= lo <= m[name] <= hi <= 1, f"{name} interval order")

    for c in p["capacity"]:
        expect(c["k"] == -(-test_rows * c["share"] // 100), f"k at {c['share']}%")
        expect(c["found"] + c["missed"] == test_churners, f"found + missed at {c['share']}%")
        expect(c["found_no_complaint"] <= min(c["found"], c["non_complainers_reviewed"]), f"no-complaint hits {c}")
        expect(math.isclose(c["random_expected"], c["k"] * test_churners / test_rows, abs_tol=1e-4),
               f"random expectation at {c['share']}%")
        expect(math.isclose(c["lift"], c["found"] / c["random_expected"], abs_tol=1e-4), f"lift at {c['share']}%")
        expect(math.isclose(c["precision"], c["found"] / c["k"], abs_tol=1e-6), f"precision@k {c['share']}%")
        expect(math.isclose(c["recall"], c["found"] / test_churners, abs_tol=1e-6), f"recall@k {c['share']}%")
        expect(0 <= c["precision_lo"] <= c["precision"] <= c["precision_hi"] <= 1,
               f"precision@k interval {c['share']}%")
    expect(p["equal_budget"]["k"] == p["test"]["complainers"], "equal budget equals test complainers")
    expect(p["equal_budget"]["complaints_only_hits"] == p["test"]["complainer_churners"], "complaints-only hits")
    d = p["decline_check"]
    lo, hi = d["non_complainer_rate_ci95"]
    expect(0 <= lo <= d["non_complainer_rate_on_list"] <= hi <= 1, "decline check interval order")
    ten = next(c for c in p["capacity"] if c["share"] == 10)
    expect(math.isclose(d["precision_at_10pct_ci95_low"], ten["precision_lo"], abs_tol=1e-6),
           "decline check matches the 10% interval")
    expect(len(p["model"]["terms"]) == 20, "20 model terms")
    expect(set(p["sensitivity"]) == {"all_rows", "one_copy_per_row"}, "sensitivity view names")
    if problems:
        raise ValueError("Dashboard invariants failed:\n- " + "\n- ".join(problems))


def render(payload: dict) -> str:
    template = (SRC / "index.template.html").read_text(encoding="utf-8")
    css = (SRC / "styles.css").read_text(encoding="utf-8")
    js = (SRC / "app.js").read_text(encoding="utf-8")
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    data = data.replace("</", "<\\/")  # cannot close the script element early
    for marker in ("/*__CSS__*/", "/*__JS__*/", "__DATA__"):
        if template.count(marker) != 1:
            raise ValueError(f"Template must contain {marker} exactly once")
    html = template.replace("/*__CSS__*/", css).replace("/*__JS__*/", js).replace("__DATA__", data)
    return html.replace("\r\n", "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if demo/index.html is out of date")
    args = parser.parse_args(argv)

    payload = build_payload(json.loads(RESULTS.read_text(encoding="utf-8")))
    check_invariants(payload)
    html = render(payload)
    if args.check:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != html:
            print("demo/index.html is out of date: run python tools/build_demo.py", file=sys.stderr)
            return 1
        print(f"demo/index.html is up to date ({len(html.encode('utf-8')) / 1024:.0f} KB)")
        return 0
    OUT.write_bytes(html.encode("utf-8"))
    print(f"Wrote demo/index.html ({len(html.encode('utf-8')) / 1024:.0f} KB, aggregates only)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
