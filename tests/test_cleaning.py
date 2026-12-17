"""Cleaning is row-wise, keeps every row, and its counts match results.json."""
import pytest
from conftest import wilson


def test_no_rows_lost_and_categories_valid(raw, clean):
    assert len(clean) == len(raw)
    assert int(clean["churn"].sum()) == int(raw["Churn"].sum())
    assert set(clean["charge_amount"]) <= {str(i) for i in range(10)} | {"unknown"}


def test_review_flags_match_results(clean, results):
    s2 = results["stage2"]
    assert s2["zero_call_rows"] == int((clean["frequency_of_use"] == 0).sum()) == 154
    calls = clean["frequency_of_use"]
    assert s2["distinct_gt_calls_rows"] == int((clean["distinct_called_numbers"] > calls).sum()) == 120
    assert s2["failures_gt_calls_rows"] == int((clean["call_failure"] > clean["frequency_of_use"]).sum()) == 3
    assert int((clean["charge_amount"] == "unknown").sum()) == 7


def test_q1_complaint_rates(clean, results):
    for code, name in [(0, "No complaint"), (1, "Complaint")]:
        part = clean[clean["complains"] == code]
        rec = results["stage3"]["q1"][name]
        assert (rec["customers"], rec["churned"]) == (len(part), int(part["churn"].sum()))
        low, high = wilson(rec["churned"], rec["customers"])
        assert rec["ci95_low"] == pytest.approx(low, abs=1e-6)
        assert rec["ci95_high"] == pytest.approx(high, abs=1e-6)


def test_q2_call_bands(clean, results):
    nc = clean[clean["complains"] == 0]
    bands = {"0": (0, 0), "1–20": (1, 20), "21–50": (21, 50), "51–100": (51, 100), "101+": (101, 10**9)}
    stored = results["stage3"]["q2_no_complaint_call_bands"]
    assert set(stored) == set(bands)
    for name, (lo, hi) in bands.items():
        part = nc[nc["frequency_of_use"].between(lo, hi)]
        assert (stored[name]["customers"], stored[name]["churned"]) == (len(part), int(part["churn"].sum()))
    assert sum(b["customers"] for b in stored.values()) == len(nc)


def test_q3_tariff_and_tenure(clean, results):
    s3 = results["stage3"]
    for code, name in [(1, "Pay as you go"), (2, "Contractual")]:
        part = clean[clean["tariff_plan"] == code]
        assert (s3["q3_by_tariff"][name]["customers"], s3["q3_by_tariff"][name]["churned"]) == (
            len(part), int(part["churn"].sum()))
    tenure = {"0–12": (0, 12), "13–24": (13, 24), "25–36": (25, 36), "37+": (37, 10**9)}
    for name, (lo, hi) in tenure.items():
        part = clean[clean["subscription_length"].between(lo, hi)]
        assert s3["q3_by_tenure"][name]["customers"] == len(part)
        assert s3["q3_by_tenure"][name]["churned"] == int(part["churn"].sum())


def test_wilson_interval_properties():
    low, high = wilson(0, 7)
    assert low == pytest.approx(0.0, abs=1e-12)
    assert high == pytest.approx(1.959963984540054**2 / (7 + 1.959963984540054**2))
    a, b = wilson(30, 100)
    c, d = wilson(70, 100)
    assert a == pytest.approx(1 - d) and b == pytest.approx(1 - c), "symmetric around 0.5"
    lo, hi = wilson(44, 98)
    assert lo < 44 / 98 < hi
