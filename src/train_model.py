"""End-to-end training, CV model selection, calibration, threshold tuning, and evaluation."""

from __future__ import annotations

import json
import logging
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import shap
import sklearn
import xgboost as xgb
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    fbeta_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.config import (
    BINARY_COLS,
    CALIBRATED_PIPELINE_PATH,
    DATA_PATH,
    FEATURE_SHORT_NAMES,
    METRICS_PATH,
    MODELS_DIR,
    NUMERIC_OR_ORDINAL_TO_SCALE,
    RANDOM_STATE,
    BASE_PIPELINE_PATH,
)
from src.features import CardioFeatureEngineer, ENGINEERED_COLS
from src.preprocess import load_and_validate_data, split_fit_calibration, split_train_test

try:
    from sklearn.frozen import FrozenEstimator
except ImportError:  # pragma: no cover - fallback for scikit-learn < 1.6
    FrozenEstimator = None

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

ENGINEERED_AUC_GAIN_THRESHOLD = 0.002


def build_preprocessor(use_engineered: bool = False) -> ColumnTransformer:
    """Create the ColumnTransformer scaling numeric/ordinal features and passing binary ones through."""
    scale_cols = list(NUMERIC_OR_ORDINAL_TO_SCALE)
    if use_engineered:
        scale_cols.extend(ENGINEERED_COLS)

    return ColumnTransformer(
        transformers=[
            ("scaler", StandardScaler(), scale_cols),
            ("binary", "passthrough", list(BINARY_COLS)),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )


def build_pipeline(classifier, use_engineered: bool = False) -> Pipeline:
    """Assemble the sklearn Pipeline accepting the 21 raw feature columns."""
    steps: list[tuple[str, Any]] = []
    if use_engineered:
        steps.append(("features", CardioFeatureEngineer()))
    steps.append(("preprocessor", build_preprocessor(use_engineered=use_engineered)))
    steps.append(("classifier", classifier))
    return Pipeline(steps=steps)


def calibrate_fitted_pipeline(
    base_pipeline: Pipeline,
    X_cal: pd.DataFrame,
    y_cal: pd.Series,
) -> tuple[CalibratedClassifierCV, str]:
    """Calibrate an already-fitted pipeline on a held-out calibration split."""
    n_cal = len(y_cal)
    n_pos = int((y_cal == 1).sum())
    method = "isotonic" if (n_cal >= 1000 and n_pos >= 100) else "sigmoid"

    if FrozenEstimator is not None:
        calibrator = CalibratedClassifierCV(
            estimator=FrozenEstimator(base_pipeline),
            method=method,
        )
    else:  # pragma: no cover
        calibrator = CalibratedClassifierCV(
            estimator=base_pipeline,
            method=method,
            cv="prefit",
        )

    calibrator.fit(X_cal, y_cal)
    return calibrator, method


def find_optimal_f2_threshold(
    y_true: pd.Series | np.ndarray,
    y_prob: np.ndarray,
) -> tuple[float, float]:
    """Find the threshold in [0.05, 0.90] maximizing F2 score on the calibration split."""
    y_arr = np.asarray(y_true, dtype=int)
    best_thresh = 0.50
    best_f2 = -1.0

    for thresh in np.linspace(0.05, 0.90, 851):
        preds = (y_prob >= thresh).astype(int)
        score = float(fbeta_score(y_arr, preds, beta=2, zero_division=0))
        if score > best_f2:
            best_f2 = score
            best_thresh = float(round(thresh, 4))

    return best_thresh, round(best_f2, 6)


def _downsample_curve(x_vals: np.ndarray, y_vals: np.ndarray, max_points: int = 120) -> tuple[list[float], list[float]]:
    """Downsample curve arrays evenly while preserving endpoints."""
    if len(x_vals) <= max_points:
        return [round(float(v), 5) for v in x_vals], [round(float(v), 5) for v in y_vals]
    indices = np.linspace(0, len(x_vals) - 1, max_points, dtype=int)
    indices = np.unique(indices)
    return (
        [round(float(x_vals[i]), 5) for i in indices],
        [round(float(y_vals[i]), 5) for i in indices],
    )


def evaluate_on_test(
    calibrated_pipeline: Any,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    threshold: float,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Compute threshold-independent, threshold-dependent, and curve metrics on the test set."""
    y_true = np.asarray(y_test, dtype=int)
    y_prob = np.asarray(calibrated_pipeline.predict_proba(X_test)[:, 1], dtype=float)
    y_pred = (y_prob >= threshold).astype(int)

    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
    accuracy = float((tp + tn) / len(y_true))
    test_prev = float(y_true.mean())
    mean_prob = float(y_prob.mean())
    cal_diff_pp = abs(mean_prob - test_prev) * 100.0

    metrics = {
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 6),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 6),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 6),
        "mean_predicted_prob": round(mean_prob, 6),
        "test_prevalence": round(test_prev, 6),
        "calibration_diff_percentage_points": round(cal_diff_pp, 4),
        "threshold": round(float(threshold), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 6),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 6),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 6),
        "f2": round(float(fbeta_score(y_true, y_pred, beta=2, zero_division=0)), 6),
        "specificity": round(specificity, 6),
        "accuracy_caveat": round(accuracy, 6),
        "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
    }

    fpr, tpr, _ = roc_curve(y_true, y_prob)
    prec, rec, _ = precision_recall_curve(y_true, y_prob)
    prob_true, prob_pred = calibration_curve(y_true, y_prob, n_bins=10, strategy="uniform")

    fpr_s, tpr_s = _downsample_curve(fpr, tpr)
    rec_s, prec_s = _downsample_curve(rec, prec)

    curves = {
        "roc": {"fpr": fpr_s, "tpr": tpr_s},
        "pr": {"recall": rec_s, "precision": prec_s},
        "reliability": {
            "prob_pred": [round(float(v), 5) for v in prob_pred],
            "prob_true": [round(float(v), 5) for v in prob_true],
        },
    }
    return metrics, curves


def extract_feature_importances(base_pipeline: Pipeline) -> list[dict[str, Any]]:
    """Extract normalized global feature importances from the winning base pipeline."""
    preprocessor = base_pipeline.named_steps["preprocessor"]
    clf = base_pipeline.named_steps["classifier"]

    raw_names = [
        str(name).split("__", 1)[1] if "__" in str(name) else str(name)
        for name in preprocessor.get_feature_names_out()
    ]

    if hasattr(clf, "feature_importances_"):
        raw_vals = np.asarray(clf.feature_importances_, dtype=float)
    elif hasattr(clf, "coef_"):
        raw_vals = np.abs(np.asarray(clf.coef_[0], dtype=float))
    else:
        raw_vals = np.zeros(len(raw_names), dtype=float)

    total = float(raw_vals.sum())
    norm_vals = raw_vals / total if total > 0 else raw_vals

    items = [
        {
            "feature": name,
            "label": FEATURE_SHORT_NAMES.get(name, name),
            "importance": round(float(imp), 6),
        }
        for name, imp in zip(raw_names, norm_vals)
    ]
    items.sort(key=lambda x: x["importance"], reverse=True)
    return items


def _check_engineered_features(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    cv: StratifiedKFold,
    scale_pos_weight: float,
) -> tuple[bool, dict[str, Any]]:
    """Evaluate whether CardioFeatureEngineer improves CV ROC-AUC by >= 0.002."""
    logger.info("Testing optional engineered features via 5-fold CV...")
    probes = {
        "Logistic Regression": LogisticRegression(
            class_weight="balanced",
            max_iter=1000,
            random_state=RANDOM_STATE,
        ),
        "XGBoost (baseline)": xgb.XGBClassifier(
            tree_method="hist",
            scale_pos_weight=scale_pos_weight,
            n_estimators=200,
            max_depth=4,
            learning_rate=0.05,
            eval_metric="logloss",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
    }

    comparison: dict[str, dict[str, float]] = {}
    max_delta = -1.0

    for name, clf in probes.items():
        pipe_plain = build_pipeline(clone(clf), use_engineered=False)
        pipe_fe = build_pipeline(clone(clf), use_engineered=True)

        res_plain = cross_validate(pipe_plain, X_train, y_train, cv=cv, scoring="roc_auc", n_jobs=1)
        res_fe = cross_validate(pipe_fe, X_train, y_train, cv=cv, scoring="roc_auc", n_jobs=1)

        auc_plain = float(np.mean(res_plain["test_score"]))
        auc_fe = float(np.mean(res_fe["test_score"]))
        delta = auc_fe - auc_plain
        max_delta = max(max_delta, delta)

        comparison[name] = {
            "cv_roc_auc_without_fe": round(auc_plain, 6),
            "cv_roc_auc_with_fe": round(auc_fe, 6),
            "delta": round(delta, 6),
        }
        logger.info(
            "Engineered feature probe (%s): without=%.5f, with=%.5f, delta=%+.5f",
            name,
            auc_plain,
            auc_fe,
            delta,
        )

    keep = max_delta >= ENGINEERED_AUC_GAIN_THRESHOLD
    logger.info(
        "Engineered features decision: %s (max delta=%+.5f, threshold=%.3f)",
        "KEEP" if keep else "DROP",
        max_delta,
        ENGINEERED_AUC_GAIN_THRESHOLD,
    )
    return keep, comparison


def run_training(
    csv_path: Path | str = DATA_PATH,
    models_dir: Path | str = MODELS_DIR,
) -> dict[str, Any]:
    """Execute full training pipeline and write joblib artifacts + metrics.json."""
    df, data_summary = load_and_validate_data(csv_path)
    X_train, X_test, y_train, y_test = split_train_test(df, test_size=0.20, random_state=RANDOM_STATE)

    n_neg = int((y_train == 0).sum())
    n_pos = int((y_train == 1).sum())
    scale_pos_weight = float(n_neg / n_pos)
    logger.info("Train split: %d rows (pos=%d, neg=%d, scale_pos_weight=%.3f)", len(X_train), n_pos, n_neg, scale_pos_weight)

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    use_engineered, fe_comparison = _check_engineered_features(X_train, y_train, skf, scale_pos_weight)

    scoring = {
        "roc_auc": "roc_auc",
        "pr_auc": "average_precision",
        "recall": "recall",
        "f1": "f1",
        "neg_brier": "neg_brier_score",
    }

    # 1. Logistic Regression (5-fold CV)
    logger.info("Evaluating Logistic Regression (5-fold CV)...")
    lr_pipe = build_pipeline(
        LogisticRegression(class_weight="balanced", max_iter=1000, random_state=RANDOM_STATE),
        use_engineered=use_engineered,
    )
    lr_cv = cross_validate(lr_pipe, X_train, y_train, cv=skf, scoring=scoring, n_jobs=1)

    # 2. Random Forest (RandomizedSearchCV)
    logger.info("Tuning Random Forest (RandomizedSearchCV, 15 iterations x 5 folds)...")
    rf_pipe = build_pipeline(
        RandomForestClassifier(class_weight="balanced_subsample", random_state=RANDOM_STATE, n_jobs=-1),
        use_engineered=use_engineered,
    )
    rf_param_dist = {
        "classifier__n_estimators": [150, 200, 300],
        "classifier__max_depth": [8, 10, 12, 16, None],
        "classifier__min_samples_leaf": [15, 30, 60, 100],
        "classifier__max_features": ["sqrt", 0.3, 0.5],
    }
    rf_search = RandomizedSearchCV(
        estimator=rf_pipe,
        param_distributions=rf_param_dist,
        n_iter=15,
        scoring=scoring,
        refit="roc_auc",
        cv=skf,
        random_state=RANDOM_STATE,
        n_jobs=1,
        verbose=1,
    )
    rf_search.fit(X_train, y_train)

    # 3. XGBoost (RandomizedSearchCV)
    logger.info("Tuning XGBoost (RandomizedSearchCV, 18 iterations x 5 folds)...")
    xgb_pipe = build_pipeline(
        xgb.XGBClassifier(
            tree_method="hist",
            scale_pos_weight=scale_pos_weight,
            eval_metric="logloss",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
        use_engineered=use_engineered,
    )
    xgb_param_dist = {
        "classifier__n_estimators": [150, 250, 350, 450],
        "classifier__max_depth": [3, 4, 5, 6],
        "classifier__learning_rate": [0.03, 0.05, 0.08, 0.10],
        "classifier__subsample": [0.7, 0.85, 1.0],
        "classifier__colsample_bytree": [0.7, 0.85, 1.0],
        "classifier__min_child_weight": [5, 15, 30, 50],
    }
    xgb_search = RandomizedSearchCV(
        estimator=xgb_pipe,
        param_distributions=xgb_param_dist,
        n_iter=18,
        scoring=scoring,
        refit="roc_auc",
        cv=skf,
        random_state=RANDOM_STATE,
        n_jobs=1,
        verbose=1,
    )
    xgb_search.fit(X_train, y_train)

    def _summarize_search(search: RandomizedSearchCV) -> dict[str, Any]:
        idx = int(search.best_index_)
        cv_res = search.cv_results_
        return {
            "cv_roc_auc": round(float(cv_res["mean_test_roc_auc"][idx]), 6),
            "cv_roc_auc_std": round(float(cv_res["std_test_roc_auc"][idx]), 6),
            "cv_pr_auc": round(float(cv_res["mean_test_pr_auc"][idx]), 6),
            "cv_recall": round(float(cv_res["mean_test_recall"][idx]), 6),
            "cv_f1": round(float(cv_res["mean_test_f1"][idx]), 6),
            "cv_brier": round(float(-cv_res["mean_test_neg_brier"][idx]), 6),
            "best_params": {k.replace("classifier__", ""): v for k, v in search.best_params_.items()},
        }

    cv_results = {
        "Logistic Regression": {
            "cv_roc_auc": round(float(np.mean(lr_cv["test_roc_auc"])), 6),
            "cv_roc_auc_std": round(float(np.std(lr_cv["test_roc_auc"])), 6),
            "cv_pr_auc": round(float(np.mean(lr_cv["test_pr_auc"])), 6),
            "cv_recall": round(float(np.mean(lr_cv["test_recall"])), 6),
            "cv_f1": round(float(np.mean(lr_cv["test_f1"])), 6),
            "cv_brier": round(float(-np.mean(lr_cv["test_neg_brier"])), 6),
            "best_params": {"class_weight": "balanced", "max_iter": 1000},
        },
        "Random Forest": _summarize_search(rf_search),
        "XGBoost": _summarize_search(xgb_search),
    }

    # Winner = best mean CV ROC-AUC, tie-break on CV PR-AUC
    selected_model = max(
        cv_results.keys(),
        key=lambda m: (cv_results[m]["cv_roc_auc"], cv_results[m]["cv_pr_auc"]),
    )
    logger.info("Selected model from CV: %s (CV ROC-AUC=%.5f)", selected_model, cv_results[selected_model]["cv_roc_auc"])

    candidate_templates = {
        "Logistic Regression": lr_pipe,
        "Random Forest": rf_search.best_estimator_,
        "XGBoost": xgb_search.best_estimator_,
    }

    # Split training set 75% fit / 25% calibration
    X_fit, X_cal, y_fit, y_cal = split_fit_calibration(X_train, y_train, cal_size=0.25, random_state=RANDOM_STATE)
    logger.info("Fit/Calibration split: fit=%d rows, cal=%d rows", len(X_fit), len(X_cal))

    out_dir = Path(models_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    test_results: dict[str, Any] = {}
    curves_by_model: dict[str, Any] = {}
    selected_cal_method = "isotonic"
    selected_threshold = 0.5
    selected_cal_f2 = 0.0
    selected_base_pipeline = None
    selected_cal_pipeline = None

    # Fit & calibrate each candidate on fit/cal splits, then evaluate ONCE on untouched test set
    for model_name, template_pipe in candidate_templates.items():
        logger.info("Fitting & calibrating %s on fit/calibration splits...", model_name)
        base_pipe = clone(template_pipe)
        base_pipe.fit(X_fit, y_fit)
        cal_pipe, cal_method = calibrate_fitted_pipeline(base_pipe, X_cal, y_cal)

        p_cal = cal_pipe.predict_proba(X_cal)[:, 1]
        thresh, cal_f2 = find_optimal_f2_threshold(y_cal, p_cal)

        model_test_metrics, model_curves = evaluate_on_test(cal_pipe, X_test, y_test, thresh)
        model_test_metrics["calibration_method"] = cal_method
        model_test_metrics["cal_best_f2"] = cal_f2

        test_results[model_name] = model_test_metrics
        curves_by_model[model_name] = model_curves

        if model_name == selected_model:
            selected_base_pipeline = base_pipe
            selected_cal_pipeline = cal_pipe
            selected_cal_method = cal_method
            selected_threshold = thresh
            selected_cal_f2 = cal_f2

    assert selected_base_pipeline is not None and selected_cal_pipeline is not None

    base_path = out_dir / BASE_PIPELINE_PATH.name
    cal_path = out_dir / CALIBRATED_PIPELINE_PATH.name
    metrics_path = out_dir / METRICS_PATH.name

    joblib.dump(selected_base_pipeline, base_path)
    joblib.dump(selected_cal_pipeline, cal_path)
    logger.info("Saved base pipeline to %s", base_path)
    logger.info("Saved calibrated pipeline to %s", cal_path)

    sel_test = test_results[selected_model]
    diff_pp = sel_test["calibration_diff_percentage_points"]
    cal_check = {
        "mean_test_prob": sel_test["mean_predicted_prob"],
        "test_prevalence": sel_test["test_prevalence"],
        "diff_percentage_points": diff_pp,
        "within_1_5_pp": bool(diff_pp <= 1.5),
    }

    if not cal_check["within_1_5_pp"]:
        logger.warning(
            "Calibration check warning: mean test prob differs from prevalence by %.3f pp (> 1.5 pp)",
            diff_pp,
        )

    feature_importances = extract_feature_importances(selected_base_pipeline)

    metrics_payload = {
        "selected_model": selected_model,
        "use_engineered_features": use_engineered,
        "engineered_feature_cv_comparison": fe_comparison,
        "calibration_method": selected_cal_method,
        "threshold": selected_threshold,
        "cal_best_f2": selected_cal_f2,
        "dataset": {
            "n_rows": data_summary["n_rows"],
            "n_features": data_summary["n_features"],
            "n_duplicates": data_summary["n_duplicates"],
            "n_positive": data_summary["n_positive"],
            "n_negative": data_summary["n_negative"],
            "prevalence": round(data_summary["prevalence"], 6),
            "train_rows": int(len(X_train)),
            "fit_rows": int(len(X_fit)),
            "cal_rows": int(len(X_cal)),
            "test_rows": int(len(X_test)),
            "test_prevalence": sel_test["test_prevalence"],
        },
        "calibration_check": cal_check,
        "cv_results": cv_results,
        "test_results": test_results,
        "curves": curves_by_model,
        "feature_importances": feature_importances,
        "library_versions": {
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scikit_learn": sklearn.__version__,
            "xgboost": xgb.__version__,
            "shap": shap.__version__,
            "joblib": joblib.__version__,
        },
        "random_state": RANDOM_STATE,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }

    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, indent=2)
    logger.info("Saved evaluation metrics to %s", metrics_path)
    logger.info(
        "Final Test Results (%s): ROC-AUC=%.4f, PR-AUC=%.4f, Brier=%.4f, Recall=%.4f, F2=%.4f",
        selected_model,
        sel_test["roc_auc"],
        sel_test["pr_auc"],
        sel_test["brier_score"],
        sel_test["recall"],
        sel_test["f2"],
    )
    return metrics_payload


def main() -> int:
    """CLI entrypoint for `python -m src.train_model`."""
    try:
        run_training()
        return 0
    except FileNotFoundError as exc:
        print(f"\n[ERROR] {exc}\n", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

