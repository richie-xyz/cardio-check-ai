"""Unit tests for UI input validation, BRFSS config mappings, and what-if constraints."""

from __future__ import annotations

from src.config import (
    CONSEQUENCE_FEATURES,
    EDUCATION_MAP,
    FEATURE_COLS,
    INCOME_MAP,
    MODIFIABLE_WHATIF_FEATURES,
    SAMPLE_PROFILES,
)
from src.preprocess import validate_user_inputs


def test_sample_profiles_validate_and_preserve_column_order():
    for name in ("lower_risk", "higher_risk"):
        df, errors = validate_user_inputs(SAMPLE_PROFILES[name])
        assert errors == []
        assert df is not None
        assert list(df.columns) == FEATURE_COLS
        assert len(df) == 1


def test_out_of_range_inputs_produce_inline_errors():
    bad_bmi = dict(SAMPLE_PROFILES["lower_risk"])
    bad_bmi["BMI"] = 105.0
    df, errors = validate_user_inputs(bad_bmi)
    assert df is None
    assert len(errors) == 1
    assert errors[0] == "Input error: BMI (Body Mass Index) must be between 12 and 98"

    bad_age = dict(SAMPLE_PROFILES["lower_risk"])
    bad_age["Age"] = 0
    df, errors = validate_user_inputs(bad_age)
    assert df is None
    assert errors[0] == "Input error: Age group must be between 1 and 13"

    missing_field = dict(SAMPLE_PROFILES["lower_risk"])
    missing_field["MentHlth"] = None
    df, errors = validate_user_inputs(missing_field)
    assert df is None
    assert errors[0] == "Input error: Days of poor mental health (past 30) must be between 0 and 30"


def test_whatif_excludes_non_modifiable_and_consequence_features():
    forbidden = {"Smoker", "Age", "Sex"} | set(CONSEQUENCE_FEATURES)
    assert forbidden.isdisjoint(set(MODIFIABLE_WHATIF_FEATURES))
    assert set(MODIFIABLE_WHATIF_FEATURES) == {
        "BMI",
        "PhysActivity",
        "Fruits",
        "Veggies",
        "HvyAlcoholConsump",
    }


def test_brfss_education_and_income_code_maps():
    assert set(EDUCATION_MAP.keys()) == {1, 2, 3, 4, 5, 6}
    assert set(INCOME_MAP.keys()) == {1, 2, 3, 4, 5, 6, 7, 8}
    assert "kindergarten" in EDUCATION_MAP[1].lower()
    assert "college graduate" in EDUCATION_MAP[6].lower()
    assert "$10,000" in INCOME_MAP[1]
    assert "$75,000" in INCOME_MAP[8]


def test_missing_models_and_csv_render_friendly_messages(tmp_path):
    from streamlit.testing.v1 import AppTest

    def _run_missing_app():
        from pathlib import Path
        import app

        app.CALIBRATED_PIPELINE_PATH = Path("nonexistent_cal.joblib")
        app.BASE_PIPELINE_PATH = Path("nonexistent_base.joblib")
        app.METRICS_PATH = Path("nonexistent_metrics.json")
        app.DATA_PATH = Path("nonexistent_data.csv")
        app.load_artifacts.clear()
        app.load_eda_dataframe.clear()
        assert app.load_artifacts() is None
        assert app.load_eda_dataframe(str(app.DATA_PATH)) is None
        app.render_predictor_tab(None)
        app.render_evaluation_tab(None)

    at = AppTest.from_function(_run_missing_app, default_timeout=20).run()
    assert not at.exception
    assert len(at.warning) == 2
    assert all("Model artifacts are not yet available." in w.value for w in at.warning)


