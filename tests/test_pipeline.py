"""Unit tests for pipeline preprocessing, engineered features, serialization, and explainability."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
import xgboost as xgb
from sklearn.linear_model import LogisticRegression

from src.config import EXPECTED_CSV_COLS, FEATURE_COLS, TARGET_COL
from src.explain import explain_prediction
from src.features import CardioFeatureEngineer, ENGINEERED_COLS
from src.preprocess import load_and_validate_data, validate_dataframe
from src.train_model import (
    build_pipeline,
    calibrate_fitted_pipeline,
    evaluate_on_test,
    find_optimal_f2_threshold,
)


def _make_synthetic_brfss_df(n_rows: int = 120, seed: int = 42) -> pd.DataFrame:
    """Create a tiny valid DataFrame strictly for unit tests (never used for real model training)."""
    rng = np.random.default_rng(seed)
    data = {
        "HeartDiseaseorAttack": rng.integers(0, 2, size=n_rows),
        "HighBP": rng.integers(0, 2, size=n_rows),
        "HighChol": rng.integers(0, 2, size=n_rows),
        "CholCheck": rng.integers(0, 2, size=n_rows),
        "BMI": np.round(rng.uniform(18.0, 40.0, size=n_rows), 1),
        "Smoker": rng.integers(0, 2, size=n_rows),
        "Stroke": rng.integers(0, 2, size=n_rows),
        "Diabetes": rng.integers(0, 3, size=n_rows),
        "PhysActivity": rng.integers(0, 2, size=n_rows),
        "Fruits": rng.integers(0, 2, size=n_rows),
        "Veggies": rng.integers(0, 2, size=n_rows),
        "HvyAlcoholConsump": rng.integers(0, 2, size=n_rows),
        "AnyHealthcare": rng.integers(0, 2, size=n_rows),
        "NoDocbcCost": rng.integers(0, 2, size=n_rows),
        "GenHlth": rng.integers(1, 6, size=n_rows),
        "MentHlth": rng.integers(0, 31, size=n_rows),
        "PhysHlth": rng.integers(0, 31, size=n_rows),
        "DiffWalk": rng.integers(0, 2, size=n_rows),
        "Sex": rng.integers(0, 2, size=n_rows),
        "Age": rng.integers(1, 14, size=n_rows),
        "Education": rng.integers(1, 7, size=n_rows),
        "Income": rng.integers(1, 9, size=n_rows),
    }
    return pd.DataFrame(data, columns=EXPECTED_CSV_COLS)


def test_missing_csv_raises_clear_error(tmp_path: Path):
    missing = tmp_path / "does_not_exist.csv"
    with pytest.raises(FileNotFoundError) as exc_info:
        load_and_validate_data(missing)
    msg = str(exc_info.value)
    assert "heart_disease_health_indicators_BRFSS2015.csv" in msg
    assert "Synthetic or fallback data is never used" in msg


def test_validate_dataframe_keeps_duplicates_and_rejects_bad_ranges():
    df = _make_synthetic_brfss_df(40)
    # Add an exact duplicate row
    df = pd.concat([df, df.iloc[[0]]], ignore_index=True)
    summary = validate_dataframe(df)
    assert summary["n_rows"] == 41
    assert summary["n_duplicates"] >= 1

    # Out-of-range BMI
    bad_df = df.copy()
    bad_df.loc[0, "BMI"] = 5.0
    with pytest.raises(ValueError, match="BMI"):
        validate_dataframe(bad_df)

    # Null value
    null_df = df.copy()
    null_df.loc[0, "Age"] = np.nan
    with pytest.raises(ValueError, match="null"):
        validate_dataframe(null_df)


def test_engineered_features_transformer():
    df = _make_synthetic_brfss_df(10)[FEATURE_COLS]
    fe = CardioFeatureEngineer().fit(df)
    out = fe.transform(df)
    for col in ENGINEERED_COLS:
        assert col in out.columns
    assert np.allclose(out["BMI_x_HighBP"], df["BMI"] * df["HighBP"])
    assert np.allclose(
        out["CumulativeRiskFactors"],
        df["HighBP"] + df["HighChol"] + df["Smoker"] + df["Diabetes"],
    )
    assert list(fe.get_feature_names_out(FEATURE_COLS)) == FEATURE_COLS + ENGINEERED_COLS


@pytest.mark.parametrize("use_engineered", [False, True])
def test_pipeline_fit_calibrate_joblib_fresh_process_and_explain(tmp_path: Path, use_engineered: bool):
    df = _make_synthetic_brfss_df(160)
    X = df[FEATURE_COLS]
    y = df[TARGET_COL]

    X_fit, X_cal, X_test = X.iloc[:90], X.iloc[90:130], X.iloc[130:]
    y_fit, y_cal, y_test = y.iloc[:90], y.iloc[90:130], y.iloc[130:]

    clf = xgb.XGBClassifier(
        tree_method="hist",
        n_estimators=15,
        max_depth=3,
        eval_metric="logloss",
        random_state=42,
    )
    base_pipe = build_pipeline(clf, use_engineered=use_engineered)
    base_pipe.fit(X_fit, y_fit)

    cal_pipe, method = calibrate_fitted_pipeline(base_pipe, X_cal, y_cal)
    assert method == "sigmoid"  # small calibration split triggers sigmoid fallback

    p_cal = cal_pipe.predict_proba(X_cal)[:, 1]
    thresh, _ = find_optimal_f2_threshold(y_cal, p_cal)
    metrics, curves = evaluate_on_test(cal_pipe, X_test, y_test, thresh)
    assert 0.0 <= metrics["roc_auc"] <= 1.0
    assert len(curves["roc"]["fpr"]) >= 2

    # Save and verify loading in a fresh Python process
    cal_path = tmp_path / "cal.joblib"
    joblib.dump(cal_pipe, cal_path)

    project_root = Path(__file__).resolve().parent.parent
    code = (
        "import joblib, pandas as pd; "
        "from src.config import FEATURE_COLS, SAMPLE_PROFILES; "
        f"pipe = joblib.load(r'{cal_path}'); "
        "df = pd.DataFrame([SAMPLE_PROFILES['higher_risk']], columns=FEATURE_COLS); "
        "probs = pipe.predict_proba(df); "
        "assert probs.shape == (1, 2); "
        "assert 0.0 <= float(probs[0, 1]) <= 1.0; "
        "print('FRESH_LOAD_OK')"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(project_root),
        capture_output=True,
        text=True,
        check=True,
    )
    assert "FRESH_LOAD_OK" in proc.stdout

    # Explainability on base pipeline (tree model)
    factors = explain_prediction(base_pipe, X_test.iloc[[0]], top_k=4)
    assert len(factors) == 4
    assert all(f["direction"] in {"raises", "lowers"} for f in factors)

    # Also test LogisticRegression explainability
    lr_pipe = build_pipeline(
        LogisticRegression(class_weight="balanced", max_iter=500, random_state=42),
        use_engineered=use_engineered,
    )
    lr_pipe.fit(X_fit, y_fit)
    lr_factors = explain_prediction(lr_pipe, X_test.iloc[[0]], top_k=4)
    assert len(lr_factors) == 4
    assert all(f["direction"] in {"raises", "lowers"} for f in lr_factors)

