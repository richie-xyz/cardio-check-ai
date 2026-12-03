"""Local explanation utilities using the uncalibrated base pipeline."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import shap

from src.config import FEATURE_COLS, FEATURE_SHORT_NAMES


def _strip_transformer_prefix(name: str) -> str:
    """Remove ColumnTransformer prefixes like 'scaler__' or 'binary__' if present."""
    if "__" in name:
        return name.split("__", 1)[1]
    return name


def _transform_to_classifier_input(base_pipeline, input_df: pd.DataFrame) -> tuple[np.ndarray, list[str]]:
    """Apply all pipeline steps prior to the classifier and return transformed array + feature names."""
    df = input_df[FEATURE_COLS].copy()
    X_curr = df

    steps = list(base_pipeline.named_steps.items())
    for step_name, step_obj in steps[:-1]:
        if step_name == "preprocessor":
            X_curr = step_obj.transform(X_curr)
            raw_names = list(step_obj.get_feature_names_out())
            feature_names = [_strip_transformer_prefix(str(n)) for n in raw_names]
        else:
            X_curr = step_obj.transform(X_curr)

    if "preprocessor" not in base_pipeline.named_steps:
        feature_names = list(FEATURE_COLS)

    X_arr = np.asarray(X_curr, dtype=float)
    return X_arr, feature_names


def _extract_positive_class_contributions(clf, X_arr: np.ndarray) -> np.ndarray:
    """Compute per-feature contributions on the uncalibrated model scale (log-odds for LR/XGB)."""
    if hasattr(clf, "coef_"):
        coef = np.asarray(clf.coef_, dtype=float)
        if coef.ndim == 2:
            coef = coef[0]
        return coef * X_arr[0]

    # Tree-based classifier (XGBClassifier or RandomForestClassifier)
    explainer = shap.TreeExplainer(clf)
    shap_values = explainer.shap_values(X_arr)

    if isinstance(shap_values, list):
        # Binary list [class_0, class_1]
        arr = np.asarray(shap_values[1], dtype=float)
        return arr[0] if arr.ndim == 2 else arr

    arr = np.asarray(shap_values, dtype=float)
    if arr.ndim == 3:
        # Shape: (n_samples, n_features, n_classes)
        return arr[0, :, 1]
    if arr.ndim == 2:
        # Shape: (n_samples, n_features)
        return arr[0]
    return arr


def explain_prediction(
    base_pipeline,
    input_df: pd.DataFrame,
    top_k: int = 4,
) -> list[dict[str, Any]]:
    """Return top_k ranked feature drivers (direction + plain-English label) for one profile.

    Contributions are computed on the uncalibrated base pipeline (log-odds for Logistic Regression
    and XGBoost) and are used strictly for ranking and direction, not probability percentages.
    """
    if len(input_df) != 1:
        raise ValueError("explain_prediction expects a single-row DataFrame.")

    X_arr, feature_names = _transform_to_classifier_input(base_pipeline, input_df)
    clf = base_pipeline.named_steps["classifier"]
    contributions = _extract_positive_class_contributions(clf, X_arr)

    factors: list[dict[str, Any]] = []
    for name, val in zip(feature_names, contributions):
        val_f = float(val)
        factors.append(
            {
                "feature": name,
                "label": FEATURE_SHORT_NAMES.get(name, name),
                "direction": "raises" if val_f > 0 else "lowers",
                "abs_magnitude": abs(val_f),
            }
        )

    factors.sort(key=lambda item: item["abs_magnitude"], reverse=True)
    return factors[:top_k]

