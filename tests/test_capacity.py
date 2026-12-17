"""Retention-capacity simulation recomputed with the documented ranking rule."""
import numpy as np
import pytest
from conftest import SEED


@pytest.fixture(scope="module")
def ranking(model_data):
    y = model_data["y"].iloc[model_data["test"]].to_numpy()
    comp = model_data["X"].iloc[model_data["test"]]["complains"].to_numpy()
    score = model_data["score"]
    tie_key = np.random.default_rng(SEED).permutation(len(y))
    order = np.lexsort((tie_key, -score))
    return {"y": y[order], "comp": comp[order], "score": score[order], "n": len(y), "pos": int(y.sum())}


@pytest.mark.parametrize("percent, expected_k", [(5, 32), (10, 63), (20, 126)])
def test_k_is_an_integer_ceiling(ranking, results, percent, expected_k):
    k = -(-ranking["n"] * percent // 100)
    assert k == expected_k == results["stage4"]["capacity"][f"{percent}%"]["k_reviewed"]
    assert isinstance(results["stage4"]["capacity"][f"{percent}%"]["k_reviewed"], int)


@pytest.mark.parametrize("percent", [5, 10, 20])
def test_capacity_rows(ranking, results, percent):
    row = results["stage4"]["capacity"][f"{percent}%"]
    k, pos, n = row["k_reviewed"], ranking["pos"], ranking["n"]
    top_y, top_c = ranking["y"][:k], ranking["comp"][:k]
    hits = int(top_y.sum())
    prevalence = pos / n
    assert row["churners_found"] == hits
    assert row["found_without_complaint"] == int(((top_y == 1) & (top_c == 0)).sum())
    assert row["non_complainers_reviewed"] == int((top_c == 0).sum())
    assert row["churners_missed"] == pos - hits
    assert row["precision_at_k"] == pytest.approx(hits / k, abs=1e-6)
    assert row["recall_at_k"] == pytest.approx(hits / pos, abs=1e-6)
    assert row["random_expected_hits"] == pytest.approx(k * prevalence, abs=1e-5)
    assert row["lift"] == pytest.approx((hits / k) / prevalence, abs=1e-5)
    assert row["tie_crosses_cutoff"] is bool(np.isclose(ranking["score"][k - 1], ranking["score"][k]))
    assert row["tie_crosses_cutoff"] is False, "the counts do not depend on the tie-break seed"


def test_headline_capacity_values(results):
    c = results["stage4"]["capacity"]
    assert [c[p]["churners_found"] for p in ("5%", "10%", "20%")] == [30, 50, 71]
    assert c["10%"]["found_without_complaint"] == 9
    assert c["5%"]["churn_rate_in_non_complainers_reviewed"] is None, "0/0 is stored as null"


def test_equal_budget_comparison(ranking, model_data, results):
    eb = results["stage4"]["equal_budget"]
    comp_test = model_data["X"].iloc[model_data["test"]]["complains"].to_numpy()
    y_test = model_data["y"].iloc[model_data["test"]].to_numpy()
    assert eb["k"] == int(comp_test.sum()) == results["stage4"]["test_complainers"]
    assert eb["complaints_only_hits"] == int(y_test[comp_test == 1].sum())
    assert eb["model_hits"] == int(ranking["y"][:eb["k"]].sum())


def test_decline_rules(results):
    d, c10 = results["stage5"]["decline_check"], results["stage4"]["capacity"]["10%"]
    assert d["precision_at_10pct_ci95_low"] == pytest.approx(c10["precision_ci95_low"], abs=1e-6)
    assert d["ranking_clearly_beats_random"] is (d["precision_at_10pct_ci95_low"] > d["test_prevalence"])
    s4 = results["stage4"]
    assert d["non_complainer_base_rate"] == pytest.approx(
        s4["test_non_complainer_churners"] / s4["test_non_complainers"], abs=1e-6)
    assert d["added_value_clearly_above_base"] is (d["non_complainer_rate_ci95"][0] > d["non_complainer_base_rate"])


def test_capacities_are_nested_prefixes_of_one_ranking(ranking, results):
    """Scenario comparison subtracts counts, which is valid only if each list contains the smaller one."""
    c = results["stage4"]["capacity"]
    ks = [c[p]["k_reviewed"] for p in ("5%", "10%", "20%")]
    assert ks == sorted(ks)
    for p in ("5%", "10%", "20%"):  # every capacity is the first k rows of the same ordering
        k = c[p]["k_reviewed"]
        assert int(ranking["y"][:k].sum()) == c[p]["churners_found"]


def test_scenario_10_to_20_increment_recomputed(ranking, results):
    """From 10% to 20%: the extra reviews, churners and no-complaint churners, from the rows themselves."""
    c = results["stage4"]["capacity"]
    k10, k20 = c["10%"]["k_reviewed"], c["20%"]["k_reviewed"]
    extra_y, extra_c = ranking["y"][k10:k20], ranking["comp"][k10:k20]
    extra_found = int(extra_y.sum())
    extra_silent = int(((extra_y == 1) & (extra_c == 0)).sum())
    assert k20 - k10 == len(extra_y) == 63
    assert extra_found == c["20%"]["churners_found"] - c["10%"]["churners_found"] == 21
    assert extra_silent == c["20%"]["found_without_complaint"] - c["10%"]["found_without_complaint"] == 21
    assert extra_silent == extra_found, "every churner added between 10% and 20% had no recorded complaint"
