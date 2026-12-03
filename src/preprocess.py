"""Data loading, schema/range validation, splitting, and user-input validation."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src.config import (
    DATA_PATH,
    EXPECTED_CSV_COLS,
    FEATURE_COLS,
    FEATURE_LABELS,
    FEATURE_RANGES,
    RANDOM_STATE,
    TARGET_COL,
)

logger = logging.getLogger(__name__)


def missing_dataset_message(csv_path: Path | str = DATA_PATH) -> str:
    """Return clear instructions when the BRFSS 2015 CSV file is not found."""
    resolved = Path(csv_path).resolve()
    return (
        f"Dataset not found at: {resolved}\n\n"
        "To train CardioCheck AI:\n"
        "1. Download 'heart_disease_health_indicators_BRFSS2015.csv' from Kaggle "
        "(Heart Disease Health Indicators Dataset, CDC BRFSS 2015).\n"
        f"2. Place the file at: {resolved}\n"
        "3. Re-run: python -m src.train_model\n\n"
        "Synthetic or fallback data is never used for training."
    )


def validate_dataframe(df: pd.DataFrame) -> dict[str, Any]:
    """Validate BRFSS dataset schema, nulls, value ranges, and log summary stats."""
    if df.empty:
        raise ValueError("Dataset is empty.")

    actual_cols = list(df.columns)
    missing_cols = [c for c in EXPECTED_CSV_COLS if c not in actual_cols]
    extra_cols = [c for c in actual_cols if c not in EXPECTED_CSV_COLS]
    if missing_cols:
        raise ValueError(f"Missing expected columns: {missing_cols}")
    if extra_cols:
        raise ValueError(f"Unexpected extra columns: {extra_cols}")

    order_matches = actual_cols == EXPECTED_CSV_COLS
    null_counts = df[EXPECTED_CSV_COLS].isna().sum()
    total_nulls = int(null_counts.sum())
    if total_nulls > 0:
        bad_cols = null_counts[null_counts > 0].to_dict()
        raise ValueError(f"Dataset contains null values: {bad_cols}")

    # Validate target range
    target_vals = set(df[TARGET_COL].unique().tolist())
    if not target_vals.issubset({0, 1, 0.0, 1.0}):
        raise ValueError(f"Invalid target values in {TARGET_COL}: {sorted(target_vals)}")

    # Validate feature ranges
    range_summary: dict[str, dict[str, float]] = {}
    for col, (low, high) in FEATURE_RANGES.items():
        col_min = float(df[col].min())
        col_max = float(df[col].max())
        if col_min < low or col_max > high:
            raise ValueError(
                f"Column '{col}' has values outside allowed range [{low}, {high}]: "
                f"observed [{col_min}, {col_max}]."
            )
        range_summary[col] = {"min": col_min, "max": col_max}

    n_rows = int(len(df))
    n_duplicates = int(df.duplicated().sum())
    n_positive = int((df[TARGET_COL] == 1).sum())
    prevalence = float(n_positive / n_rows)

    summary = {
        "n_rows": n_rows,
        "n_features": len(FEATURE_COLS),
        "column_names": actual_cols,
        "column_order_matches_expected": order_matches,
        "total_nulls": total_nulls,
        "n_duplicates": n_duplicates,
        "n_positive": n_positive,
        "n_negative": n_rows - n_positive,
        "prevalence": prevalence,
        "feature_ranges_observed": range_summary,
    }

    logger.info("Dataset validated: %d rows, %d features", n_rows, len(FEATURE_COLS))
    logger.info("Column order matches expected: %s", order_matches)
    logger.info("Null count: %d", total_nulls)
    logger.info("Exact duplicate rows (retained): %d", n_duplicates)
    logger.info("Target prevalence (%s=1): %d / %d (%.2f%%)", TARGET_COL, n_positive, n_rows, prevalence * 100)

    return summary


def load_and_validate_data(csv_path: Path | str = DATA_PATH) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load the BRFSS 2015 CSV and validate schema, nulls, ranges, and duplicates."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(missing_dataset_message(path))

    df = pd.read_csv(path)
    summary = validate_dataframe(df)
    # Standardize column order without dropping duplicates
    df = df[EXPECTED_CSV_COLS].copy()
    return df, summary


def split_train_test(
    df: pd.DataFrame,
    test_size: float = 0.20,
    random_state: int = RANDOM_STATE,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Perform stratified 80/20 train/test split."""
    X = df[FEATURE_COLS].copy()
    y = df[TARGET_COL].astype(int).copy()
    return train_test_split(
        X,
        y,
        test_size=test_size,
        stratify=y,
        random_state=random_state,
    )


def split_fit_calibration(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    cal_size: float = 0.25,
    random_state: int = RANDOM_STATE,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Split training data into 75% fit and 25% calibration/validation (stratified)."""
    return train_test_split(
        X_train,
        y_train,
        test_size=cal_size,
        stratify=y_train,
        random_state=random_state,
    )


def validate_user_inputs(inputs: dict[str, Any]) -> tuple[pd.DataFrame | None, list[str]]:
    """Validate user inputs against schema & ranges, returning a 1-row DataFrame or error list."""
    errors: list[str] = []
    cleaned: dict[str, float] = {}

    for col in FEATURE_COLS:
        label = FEATURE_LABELS.get(col, col)
        low, high = FEATURE_RANGES[col]
        val = inputs.get(col)

        if val is None or (isinstance(val, float) and np.isnan(val)):
            errors.append(f"Input error: {label} must be between {low} and {high}")
            continue

        try:
            num_val = float(val)
        except (TypeError, ValueError):
            errors.append(f"Input error: {label} must be between {low} and {high}")
            continue

        if np.isnan(num_val) or np.isinf(num_val) or num_val < low or num_val > high:
            errors.append(f"Input error: {label} must be between {low} and {high}")
            continue

        cleaned[col] = num_val

    if errors:
        return None, errors

    # Build DataFrame with columns strictly in FEATURE_COLS order by name
    df = pd.DataFrame([cleaned], columns=FEATURE_COLS)
    return df, []

