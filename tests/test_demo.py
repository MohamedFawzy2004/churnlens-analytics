"""The static dashboard shows only verified aggregates from outputs/results.json."""
import json
import re
import subprocess
import sys

import build_demo
from compare_results import compare
from conftest import ROOT

HTML_PATH = ROOT / "demo" / "index.html"
CLAIMS = ROOT / "tools" / "check_claims.py"
FORBIDDEN_KEYS = {"score", "scores", "proba", "probability", "probabilities",
                  "customer", "customer_id", "id", "phone", "index"}
# Every key the payload may contain, at any depth. A new field fails this test until it is reviewed
# and added here, so per-customer data cannot enter the page unnoticed.
ALLOWED_KEYS = {
    "Complaint", "FN", "FP", "No complaint", "TN", "TP", "accuracy", "accuracy_ci95", "added_value_clearly_above_base",
    "all_rows", "average_precision", "baseline_accuracy", "blank_cells", "calls_no_complaint", "capacity",
    "charge_code_10_rows", "churned", "cleaning", "columns", "complainer_churners", "complainers", "complaint",
    "complaints_only_hits", "confusion", "csv_sha256", "customers", "dataset", "decline_check",
    "distinct_gt_calls_rows", "doi", "equal_budget", "errors_by_complaint", "exact_repeats_beyond_first", "f1",
    "failures_gt_calls_rows",
    "features", "fn", "found", "found_no_complaint", "fp", "group_overlap", "groups", "groups_with_more_than_one_row",
    "heat", "hi", "intercept", "k", "kind", "label", "licence", "licence_url", "lift", "lo", "metrics", "missed",
    "mixed_label_groups", "mixed_label_rows", "model", "model_hits", "name", "no_complaint", "non_complainer_base_rate",
    "non_complainer_churners", "non_complainer_rate_ci95", "non_complainer_rate_on_list", "non_complainers",
    "non_complainers_reviewed", "null_cells", "one_copy_per_row", "precision", "precision_at_10pct_ci95_low",
    "precision_ci95", "precision_hi", "precision_lo", "prevalence", "profile_groups", "publisher", "random_expected",
    "ranking_clearly_beats_random", "recall", "recall_ci95", "repeated_profiles", "retained", "row_overlap", "rows",
    "rows_in_repeated_profiles", "sensitivity", "share", "source", "split", "tariff", "tenure", "term", "terms", "test",
    "test_churners", "test_prevalence", "test_rows", "threshold", "tie_crosses_cutoff", "tied_score_rows", "tn", "tp",
    "train_churners", "train_rows", "unparseable_cells", "url", "value", "year", "zero_call_rows",
}


def embedded_payload() -> dict:
    html = HTML_PATH.read_text(encoding="utf-8")
    match = re.search(r'<script type="application/json" id="payload">(.*?)</script>', html, re.S)
    assert match, "payload script element is missing"
    return json.loads(match.group(1))


def walk(value, path="$"):
    yield path, value
    if isinstance(value, dict):
        for key, item in value.items():
            yield from walk(item, f"{path}.{key}")
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from walk(item, f"{path}[{i}]")


def test_embedded_payload_is_built_from_results(results):
    expected = build_demo.build_payload(results)
    assert compare(embedded_payload(), expected, tol=0) == []


def test_payload_invariants_hold(results):
    build_demo.check_invariants(build_demo.build_payload(results))


def test_key_numbers_match_results(results):
    p = embedded_payload()
    assert p["dataset"]["rows"] == results["stage1"]["rows"] == 3150
    assert sum(p["confusion"].values()) == 629
    assert [c["k"] for c in p["capacity"]] == [32, 63, 126]
    assert [c["found"] for c in p["capacity"]] == [30, 50, 71]
    assert p["equal_budget"]["k"] == 49


def test_no_row_level_data():
    for path, value in walk(embedded_payload()):
        if isinstance(value, list):
            assert len(value) <= 30, f"{path} has {len(value)} entries: looks row-level"
        if isinstance(value, dict):
            assert set(value) <= ALLOWED_KEYS, f"{path} has unreviewed keys {set(value) - ALLOWED_KEYS}"
            assert not FORBIDDEN_KEYS & {k.lower() for k in value}, f"{path} has a per-customer field"


def test_html_is_up_to_date():
    assert build_demo.main(["--check"]) == 0


def test_no_external_resources():
    html = HTML_PATH.read_text(encoding="utf-8")
    assert not re.search(r"<(script|link|img|iframe|source|video|audio)[^>]+(src|href)=[\"']?(https?:)?//", html, re.I)
    assert not re.search(r"\b(fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|importScripts)\s*\(", html)
    assert not re.search(r"url\(\s*[\"']?(https?:)?//", html, re.I) and "@import" not in html
    assert not re.search(r"\.(src|srcset)\s*=|new\s+Image\s*\(|createElement\(\s*[\"'](script|img|iframe|link)", html)


def test_size_budget():
    assert HTML_PATH.stat().st_size < 150 * 1024


def run_claims(path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(CLAIMS), str(path)], capture_output=True, text=True, cwd=ROOT)


def test_readme_numbers_are_evidenced():
    result = run_claims(ROOT / "README.md")
    assert result.returncode == 0, result.stdout + result.stderr


def test_noscript_numbers_are_evidenced(tmp_path):
    html = (ROOT / "demo" / "src" / "index.template.html").read_text(encoding="utf-8")
    text = re.sub(r"<[^>]+>", " ", re.search(r"<noscript>(.*?)</noscript>", html, re.S).group(1))
    (tmp_path / "noscript.md").write_text(text, encoding="utf-8")
    result = run_claims(tmp_path / "noscript.md")
    assert result.returncode == 0, result.stdout + result.stderr
