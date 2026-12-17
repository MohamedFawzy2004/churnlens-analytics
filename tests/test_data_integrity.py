"""The raw dataset is the untouched UCI file and has the documented schema."""
import hashlib

from conftest import CSV_PATH, CSV_SHA256

RAW_COLUMNS = ["Call  Failure", "Complains", "Subscription  Length", "Charge  Amount", "Seconds of Use",
               "Frequency of use", "Frequency of SMS", "Distinct Called Numbers", "Age Group", "Tariff Plan",
               "Status", "Age", "Customer Value", "Churn"]


def test_csv_hash_is_unchanged():
    assert hashlib.sha256(CSV_PATH.read_bytes()).hexdigest() == CSV_SHA256


def test_schema(raw):
    assert list(raw.columns) == RAW_COLUMNS
    assert raw.shape == (3150, 14)
    assert all(raw[c].dtype.kind in "if" for c in raw.columns), "every column is numeric"
    assert int(raw.isna().sum().sum()) == 0
    assert (raw.to_numpy() >= 0).all(), "no negative counts or durations"


def test_value_domains(raw):
    assert set(raw["Churn"]) == {0, 1}
    assert set(raw["Complains"]) == {0, 1}
    assert set(raw["Tariff Plan"]) == {1, 2}
    assert set(raw["Status"]) == {1, 2}
    assert set(raw["Charge  Amount"]) <= set(range(11))


def test_headline_counts_match_results(raw, results):
    s1, s2 = results["stage1"], results["stage2"]
    assert (s1["rows"], s1["columns"]) == raw.shape
    assert s1["churn_cases"] == int(raw["Churn"].sum()) == 495
    assert s2["exact_repeats_beyond_first"] == int(raw.duplicated().sum()) == 300
    assert s2["rows_in_repeated_profiles"] == int(raw.duplicated(keep=False).sum())
    assert s2["charge_code_10_rows"] == int((raw["Charge  Amount"] == 10).sum()) == 7
