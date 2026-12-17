"""Model metrics recomputed from an independent refit of the frozen pipeline."""
import pytest
from conftest import wilson
from sklearn.metrics import average_precision_score, confusion_matrix


@pytest.fixture(scope="module")
def counts(model_data):
    y_test = model_data["y"].iloc[model_data["test"]]
    pred = (model_data["score"] >= 0.5).astype(int)
    tn, fp, fn, tp = (int(v) for v in confusion_matrix(y_test, pred, labels=[0, 1]).ravel())
    return {"tn": tn, "fp": fp, "fn": fn, "tp": tp, "y_test": y_test}


def test_confusion_matrix(counts, results):
    cm = results["stage4"]["confusion_matrix"]
    assert cm["labels"] == [0, 1]
    assert {k: counts[k] for k in ("tn", "fp", "fn", "tp")} == {k: cm[k] for k in ("tn", "fp", "fn", "tp")}
    assert (cm["tn"], cm["fp"], cm["fn"], cm["tp"]) == (525, 6, 54, 44)
    assert sum(cm[k] for k in ("tn", "fp", "fn", "tp")) == results["stage4"]["split"]["test_rows"]
    assert cm["fn"] + cm["tp"] == results["stage4"]["split"]["test_churners"]


def test_metric_arithmetic(results):
    cm, m = results["stage4"]["confusion_matrix"], results["stage4"]["metrics"]
    n = sum(cm[k] for k in ("tn", "fp", "fn", "tp"))
    precision, recall = cm["tp"] / (cm["tp"] + cm["fp"]), cm["tp"] / (cm["tp"] + cm["fn"])
    assert m["accuracy"] == pytest.approx((cm["tn"] + cm["tp"]) / n, abs=1e-6)
    assert m["precision"] == pytest.approx(precision, abs=1e-6)
    assert m["recall"] == pytest.approx(recall, abs=1e-6)
    assert m["f1"] == pytest.approx(2 * precision * recall / (precision + recall), abs=1e-6)


def test_average_precision(model_data, counts, results):
    ap = average_precision_score(counts["y_test"], model_data["score"])
    assert results["stage4"]["metrics"]["average_precision"] == pytest.approx(ap, abs=1e-6)


def test_baseline_uses_training_majority(model_data, results):
    s4 = results["stage4"]
    majority = int(model_data["y"].iloc[model_data["train"]].value_counts().idxmax())
    y_test = model_data["y"].iloc[model_data["test"]]
    assert s4["majority_class"] == majority == 0
    assert s4["baseline_accuracy"] == pytest.approx(float((y_test == majority).mean()), abs=1e-6)
    assert s4["metrics"]["accuracy"] > s4["baseline_accuracy"]


def test_confidence_intervals(results):
    cm, m = results["stage4"]["confusion_matrix"], results["stage4"]["metrics"]
    n = sum(cm[k] for k in ("tn", "fp", "fn", "tp"))
    pairs = {"accuracy": (cm["tn"] + cm["tp"], n), "precision": (cm["tp"], cm["tp"] + cm["fp"]),
             "recall": (cm["tp"], cm["tp"] + cm["fn"])}
    for name, (k, total) in pairs.items():
        low, high = m[f"{name}_ci95"]
        assert low < m[name] < high
        assert (low, high) == pytest.approx(wilson(k, total), abs=1e-6)


def test_errors_by_complaint(model_data, counts, results):
    X_test = model_data["X"].iloc[model_data["test"]]
    pred = (model_data["score"] >= 0.5).astype(int)
    y = counts["y_test"].to_numpy()
    comp = X_test["complains"].to_numpy()
    outcome = {"TP": (y == 1) & (pred == 1), "FN": (y == 1) & (pred == 0),
               "FP": (y == 0) & (pred == 1), "TN": (y == 0) & (pred == 0)}
    stored = results["stage4"]["errors_by_complaint"]
    for name, mask in outcome.items():
        assert stored[name] == {"Complaint": int((mask & (comp == 1)).sum()),
                                "No complaint": int((mask & (comp == 0)).sum())}


def test_coefficients(model_data, results):
    clf = model_data["model"].named_steps["classifier"]
    assert clf.n_iter_[0] < clf.max_iter, "solver converged"
    stored = results["stage4"]["coefficients"]
    assert len(stored) == clf.coef_.shape[1] == 20
    assert stored["complains"] == pytest.approx(clf.coef_[0][6], abs=1e-6)
    assert results["stage4"]["intercept"] == pytest.approx(clf.intercept_[0], abs=1e-6)
