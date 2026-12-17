"""Train/test isolation and leakage prevention."""
import numpy as np
import pandas as pd
from conftest import FEATURES, NUMERIC, SEED
from sklearn.model_selection import StratifiedGroupKFold

FORBIDDEN = {"churn", "status", "customer_value", "age", "age_group"}


def test_inputs_are_the_frozen_nine(results):
    assert results["stage4"]["features"] == results["stage2"]["features"] == FEATURES
    assert not FORBIDDEN & set(FEATURES), "target and excluded columns never enter the model"


def test_split_matches_results(model_data, results):
    y, train, test, groups = model_data["y"], model_data["train"], model_data["test"], model_data["groups"]
    split = results["stage4"]["split"]
    assert (len(train), len(test)) == (split["train_rows"], split["test_rows"]) == (2521, 629)
    assert (int(y.iloc[train].sum()), int(y.iloc[test].sum())) == (split["train_churners"], split["test_churners"])
    assert len(set(groups)) == split["profile_groups"] == 2785
    sizes = pd.Series(groups).value_counts()
    assert int((sizes > 1).sum()) == split["groups_with_more_than_one_row"]
    mixed = pd.Series(y.to_numpy()).groupby(groups).nunique()
    assert int((mixed > 1).sum()) == split["mixed_label_groups"]


def test_no_overlap_and_full_coverage(model_data):
    train, test, groups = model_data["train"], model_data["test"], model_data["groups"]
    assert set(train).isdisjoint(test)
    assert set(groups[train]).isdisjoint(groups[test]), "no identical profile on both sides"
    assert sorted(np.concatenate([train, test]).tolist()) == list(range(len(groups)))
    assert model_data["y"].iloc[train].nunique() == 2 and model_data["y"].iloc[test].nunique() == 2


def test_groups_do_not_use_labels(model_data):
    """Shuffling the labels must not change the groups: they are built from inputs only."""
    X, y = model_data["X"], model_data["y"]
    shuffled = X.assign(churn=np.random.default_rng(0).permutation(y.to_numpy()))
    regrouped = pd.factorize(shuffled[list(X.columns)].astype(str).agg("|".join, axis=1))[0]
    assert np.array_equal(regrouped, model_data["groups"])


def test_split_is_the_first_fold_and_deterministic(model_data):
    X, y, groups = model_data["X"], model_data["y"], model_data["groups"]
    again = next(StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED).split(X, y, groups))
    assert np.array_equal(again[1], model_data["test"])


def test_preprocessing_learned_from_training_rows_only(model_data):
    scaler = model_data["model"].named_steps["preprocess"].named_transformers_["scale"]
    X, train = model_data["X"], model_data["train"]
    assert np.allclose(scaler.mean_, X.iloc[train][NUMERIC].mean())
    assert not np.allclose(scaler.mean_, X[NUMERIC].mean())
    encoder = model_data["model"].named_steps["preprocess"].named_transformers_["onehot"]
    assert encoder.handle_unknown == "ignore", "a test-only category cannot crash or leak"
