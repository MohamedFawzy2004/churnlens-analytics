"""Shared fixtures for the ChurnLens test suite.

Every check here recomputes its numbers independently from the raw CSV or reads
them from outputs/results.json. Nothing is imported from the notebook, so a
mistake in the notebook cannot hide itself in the tests.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data" / "raw" / "Customer Churn.csv"
RESULTS_PATH = ROOT / "outputs" / "results.json"
NOTEBOOK_PATH = ROOT / "ChurnLens.ipynb"
CSV_SHA256 = "90d5fb6bd1630cd4de4b4d28fcf8b4cb92a8f6ab7484605b0799d47386f7dbe1"

NUMERIC = ["call_failure", "subscription_length", "seconds_of_use",
           "frequency_of_use", "frequency_of_sms", "distinct_called_numbers"]
BINARY = ["complains"]
CATEGORICAL = ["tariff_plan", "charge_amount"]
FEATURES = NUMERIC + BINARY + CATEGORICAL
SEED = 42


def wilson(k: float, n: float, z: float = 1.959963984540054) -> tuple[float, float]:
    """Wilson score interval written out term by term (independent of the notebook)."""
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z / (1 + z * z / n) * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, centre - half), min(1.0, centre + half)


@pytest.fixture(scope="session")
def results() -> dict:
    return json.loads(RESULTS_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def raw() -> pd.DataFrame:
    return pd.read_csv(CSV_PATH)


@pytest.fixture(scope="session")
def clean(raw) -> pd.DataFrame:
    """Independent re-implementation of the notebook's fixed, row-wise cleaning."""
    out = raw.rename(columns=lambda c: "_".join(c.lower().split())).copy()
    out["charge_amount"] = [str(v) if 0 <= v <= 9 else "unknown" for v in out["charge_amount"]]
    return out


@pytest.fixture(scope="session")
def model_data(clean) -> dict:
    """Rebuild the frozen split and refit the frozen model from scratch."""
    X = clean[FEATURES].copy()
    X[CATEGORICAL] = X[CATEGORICAL].astype(str)
    y = clean["churn"].astype(int)
    groups = pd.factorize(X.astype(str).agg("|".join, axis=1))[0]
    train, test = next(StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED).split(X, y, groups))
    model = Pipeline([
        ("preprocess", ColumnTransformer([
            ("scale", StandardScaler(), NUMERIC),
            ("binary", "passthrough", BINARY),
            ("onehot", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ])),
        ("classifier", LogisticRegression(max_iter=1000, random_state=SEED)),
    ])
    model.fit(X.iloc[train], y.iloc[train])
    score = model.predict_proba(X.iloc[test])[:, list(model.classes_).index(1)]
    return {"X": X, "y": y, "groups": groups, "train": train, "test": test, "model": model, "score": score}
