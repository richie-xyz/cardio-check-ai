"""CardioCheck AI — Lifestyle-Based Heart Disease Screening Prototype (Streamlit App)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.config import (
    AGE_MAP,
    BASE_PIPELINE_PATH,
    BMI_WARN_RANGE,
    CALIBRATED_PIPELINE_PATH,
    DATA_PATH,
    DEFAULT_PROFILE,
    DIABETES_MAP,
    EDUCATION_MAP,
    FEATURE_COLS,
    FEATURE_SHORT_NAMES,
    GEN_HLTH_MAP,
    INCOME_MAP,
    MANDATORY_DISCLAIMER,
    METRICS_PATH,
    SAMPLE_PROFILES,
    SEX_MAP,
    TARGET_COL,
    YES_NO_MAP,
)
from src.explain import explain_prediction
from src.preprocess import validate_user_inputs
from src.ui import (
    DEMO_HEADING_HTML,
    LIFE_HEADING_HTML,
    MED_HEADING_HTML,
    SIDE_LOGO_SVG,
    TEAL_PLOTLY_PALETTE,
    apply_teal_plotly_layout,
    build_drivers_card_html,
    build_result_card_html,
    build_whatif_card_html,
    inject_theme_css,
    render_disclaimer_strip,
    render_header,
    render_leaves,
)

st.set_page_config(
    page_title="CardioCheck AI",
    page_icon="❤️",
    layout="wide",
    initial_sidebar_state="collapsed",
)


@st.cache_resource
def load_artifacts() -> tuple[Any, Any, dict[str, Any]] | None:
    """Load calibrated pipeline, base pipeline, and metrics.json if all exist."""
    if not (
        CALIBRATED_PIPELINE_PATH.exists()
        and BASE_PIPELINE_PATH.exists()
        and METRICS_PATH.exists()
    ):
        return None

    cal_pipe = joblib.load(CALIBRATED_PIPELINE_PATH)
    base_pipe = joblib.load(BASE_PIPELINE_PATH)
    with open(METRICS_PATH, "r", encoding="utf-8") as f:
        metrics = json.load(f)
    return cal_pipe, base_pipe, metrics


@st.cache_data
def load_eda_dataframe(csv_path: str = str(DATA_PATH)) -> pd.DataFrame | None:
    """Load the BRFSS 2015 CSV for Insights EDA, returning None if missing."""
    path = Path(csv_path)
    if not path.exists():
        return None
    return pd.read_csv(path)


def render_missing_models_message() -> None:
    """Display friendly setup instructions when model artifacts are absent."""
    st.warning("Model artifacts are not yet available.")
    st.markdown(
        f"""
        <div class="card" style="margin-top:14px">
            <h2>Setup required</h2>
            <p class="muted" style="margin-top:6px">
                Expected artifacts were not found in <code>{METRICS_PATH.parent}</code>:
            </p>
            <ul style="font-size:14px;line-height:1.6;color:#0B3F46">
                <li><code>models/heart_disease_pipeline.joblib</code></li>
                <li><code>models/heart_disease_base_pipeline.joblib</code></li>
                <li><code>models/metrics.json</code></li>
            </ul>
            <p style="font-size:14px;color:#0B3F46;font-weight:700;margin-bottom:4px">To generate them:</p>
            <ol style="font-size:14px;line-height:1.6;color:#0B3F46">
                <li>Place <code>heart_disease_health_indicators_BRFSS2015.csv</code> inside <code>data/</code>.</li>
                <li>Run <code>python -m src.train_model</code> from the project root.</li>
                <li>Refresh this app.</li>
            </ol>
        </div>
        """,
        unsafe_allow_html=True,
    )


def init_profile_state() -> None:
    """Initialize and restore Streamlit session state keys across tab switches."""
    st.session_state.setdefault("active_tab", "predictor")
    st.session_state.setdefault("saved_profile", dict(DEFAULT_PROFILE))
    st.session_state.setdefault(
        "saved_bmi_ui",
        {
            "bmi_mode_toggle": "Enter directly",
            "bmi_unit_system": "Metric (cm / kg)",
            "height_cm": 170.0,
            "weight_kg": 68.0,
            "height_ft": 5,
            "height_in": 7.0,
            "weight_lbs": 150.0,
        },
    )

    for key, val in st.session_state["saved_profile"].items():
        if f"inp_{key}" not in st.session_state:
            st.session_state[f"inp_{key}"] = val

    for ui_key, ui_val in st.session_state["saved_bmi_ui"].items():
        if ui_key not in st.session_state:
            st.session_state[ui_key] = ui_val


def apply_sample_profile(profile_key: str) -> None:
    """Load either the lower-risk or higher-risk sample profile into session state."""
    profile = dict(SAMPLE_PROFILES[profile_key])
    st.session_state["saved_profile"] = profile
    for key, val in profile.items():
        st.session_state[f"inp_{key}"] = val
    st.session_state["bmi_mode_toggle"] = "Enter directly"
    st.session_state["saved_bmi_ui"]["bmi_mode_toggle"] = "Enter directly"


def set_active_tab(tab_name: str) -> None:
    """Switch active sidebar section."""
    st.session_state["active_tab"] = tab_name


def compute_what_if_shifts(
    cal_pipeline: Any,
    base_df: pd.DataFrame,
    base_prob: float,
) -> list[dict[str, Any]]:
    """Evaluate single-variable association shifts for strictly modifiable inputs only."""
    row = base_df.iloc[0]
    scenarios: list[tuple[str, str, float]] = []

    current_bmi = float(row["BMI"])
    if current_bmi > 18.0:
        target_bmi = round(max(12.0, current_bmi - 4.0), 1)
        if target_bmi < current_bmi:
            diff_bmi = current_bmi - target_bmi
            scenarios.append(("BMI", f"BMI {diff_bmi:.0f} points lower", target_bmi))

    if int(row["PhysActivity"]) == 0:
        scenarios.append(("PhysActivity", "Any physical activity", 1.0))
    if int(row["Fruits"]) == 0:
        scenarios.append(("Fruits", "Fruit every day", 1.0))
    if int(row["Veggies"]) == 0:
        scenarios.append(("Veggies", "Vegetables every day", 1.0))
    if int(row["HvyAlcoholConsump"]) == 1:
        scenarios.append(("HvyAlcoholConsump", "Not a heavy drinker", 0.0))

    results: list[dict[str, Any]] = []
    for col, description, new_val in scenarios:
        mod_df = base_df.copy()
        mod_df[col] = new_val
        new_prob = float(cal_pipeline.predict_proba(mod_df)[0, 1])
        diff_pp = (base_prob - new_prob) * 100.0
        results.append(
            {
                "feature": col,
                "description": description,
                "new_prob": new_prob,
                "diff_pp": diff_pp,
            }
        )
    return results


def _render_select_row(col: str, label: str, options_map: dict[int, str]) -> int:
    """Render a single styled row with question text on the left and a selectbox on the right."""
    with st.container(key=f"row_{col}"):
        st.markdown(f'<span class="q">{label}</span>', unsafe_allow_html=True)
        return st.selectbox(
            label,
            options=list(options_map.keys()),
            format_func=lambda k: options_map[k],
            key=f"inp_{col}",
            label_visibility="collapsed",
        )


def _render_yes_no_row(col: str, label: str) -> int:
    """Render a single styled row with question text on the left and Yes/No segmented pill on the right."""
    with st.container(key=f"row_{col}"):
        st.markdown(f'<span class="q">{label}</span>', unsafe_allow_html=True)
        return st.radio(
            label,
            options=[1, 0],
            format_func=lambda k: YES_NO_MAP[k],
            horizontal=True,
            key=f"inp_{col}",
            label_visibility="collapsed",
        )


def _render_slider_row(col: str, label: str) -> int:
    """Render a single styled row with question text on the left and teal slider + bold value on the right."""
    with st.container(key=f"row_{col}"):
        st.markdown(f'<span class="q">{label}</span>', unsafe_allow_html=True)
        with st.container(key=f"sl_{col}"):
            val = st.slider(
                label,
                min_value=0,
                max_value=30,
                step=1,
                key=f"inp_{col}",
                label_visibility="collapsed",
            )
            st.markdown(f'<b class="cc-sl-val">{val}</b>', unsafe_allow_html=True)
            return int(val)


def render_predictor_tab(artifacts: tuple[Any, Any, dict[str, Any]] | None) -> None:
    """Render Tab 1: Predictor matching teal_reference.html."""
    render_disclaimer_strip(MANDATORY_DISCLAIMER)
    init_profile_state()

    if artifacts is None:
        render_missing_models_message()
        return

    cal_pipeline, base_pipeline, metrics = artifacts
    threshold = float(metrics["threshold"])
    dataset_prev = float(metrics["dataset"]["prevalence"])

    # Teal quick-action banner
    with st.container(key="cc_banner"):
        st.markdown("Answer 21 quick questions. Nothing is saved.")
        with st.container(key="cc_banner_btns"):
            st.button(
                "Load lower-risk example",
                key="btn_low_sample",
                on_click=apply_sample_profile,
                args=("lower_risk",),
            )
            st.button(
                "Load higher-risk example",
                key="btn_high_sample",
                on_click=apply_sample_profile,
                args=("higher_risk",),
            )

    # Two-column grid: left input cards, right sticky result column
    with st.container(key="cc_grid"):
        with st.container(key="cc_lstack"):
            # Card 1: Demographics and body metrics
            with st.container(key="card_demo"):
                st.markdown(DEMO_HEADING_HTML, unsafe_allow_html=True)
                age_val = _render_select_row("Age", "Age group", AGE_MAP)
                sex_val = _render_select_row("Sex", "Sex", SEX_MAP)
                edu_val = _render_select_row("Education", "Education", EDUCATION_MAP)
                inc_val = _render_select_row("Income", "Household income", INCOME_MAP)

                # BMI row matching reference: label + Calculate/Enter directly seg + numeric box
                with st.container(key="row_BMI"):
                    st.markdown(
                        '<span class="q">BMI<br><small>Calculator or direct entry</small></span>',
                        unsafe_allow_html=True,
                    )
                    bmi_mode = st.radio(
                        "BMI input method",
                        options=["Calculate", "Enter directly"],
                        horizontal=True,
                        key="bmi_mode_toggle",
                        label_visibility="collapsed",
                    )
                    if bmi_mode == "Enter directly":
                        bmi_val = float(
                            st.number_input(
                                "BMI",
                                step=0.5,
                                format="%.1f",
                                key="inp_BMI",
                                label_visibility="collapsed",
                            )
                        )
                    else:
                        if st.session_state["bmi_unit_system"] == "Metric (cm / kg)":
                            h_cm_cur = float(st.session_state["height_cm"])
                            w_kg_cur = float(st.session_state["weight_kg"])
                            bmi_preview = round(w_kg_cur / ((max(1.0, h_cm_cur) / 100.0) ** 2), 1)
                        else:
                            h_in_cur = max(
                                1.0,
                                (int(st.session_state["height_ft"]) * 12.0) + float(st.session_state["height_in"]),
                            )
                            w_lbs_cur = float(st.session_state["weight_lbs"])
                            bmi_preview = round((w_lbs_cur / (h_in_cur**2)) * 703.0, 1)
                        bmi_val = bmi_preview
                        st.markdown(
                            f'<div class="cc-num-readonly">{bmi_preview:.1f}</div>',
                            unsafe_allow_html=True,
                        )

                if bmi_mode == "Calculate":
                    with st.container(key="bmi_calc_box"):
                        unit_sys = st.radio(
                            "BMI unit system",
                            options=["Metric (cm / kg)", "Imperial (ft/in / lbs)"],
                            horizontal=True,
                            key="bmi_unit_system",
                            label_visibility="collapsed",
                        )
                        if unit_sys == "Metric (cm / kg)":
                            bc1, bc2 = st.columns(2)
                            with bc1:
                                h_cm = st.number_input(
                                    "Height (cm)", min_value=50.0, max_value=260.0, step=1.0, key="height_cm"
                                )
                            with bc2:
                                w_kg = st.number_input(
                                    "Weight (kg)", min_value=20.0, max_value=350.0, step=0.5, key="weight_kg"
                                )
                            bmi_val = round(w_kg / ((h_cm / 100.0) ** 2), 1)
                        else:
                            bc1, bc2, bc3 = st.columns(3)
                            with bc1:
                                h_ft = st.number_input("Height (ft)", min_value=2, max_value=8, step=1, key="height_ft")
                            with bc2:
                                h_in = st.number_input(
                                    "Height (in)", min_value=0.0, max_value=11.9, step=0.5, key="height_in"
                                )
                            with bc3:
                                w_lbs = st.number_input(
                                    "Weight (lbs)", min_value=50.0, max_value=750.0, step=1.0, key="weight_lbs"
                                )
                            total_in = max(1.0, (h_ft * 12.0) + h_in)
                            bmi_val = round((w_lbs / (total_in**2)) * 703.0, 1)

                if not (BMI_WARN_RANGE[0] <= bmi_val <= BMI_WARN_RANGE[1]) and (12.0 <= bmi_val <= 98.0):
                    st.warning(
                        f"BMI ({bmi_val:.1f}) is outside the typical range ({BMI_WARN_RANGE[0]:.0f}–{BMI_WARN_RANGE[1]:.0f}). "
                        "Please verify your entry."
                    )

            # Card 2: Medical history
            with st.container(key="card_med"):
                st.markdown(MED_HEADING_HTML, unsafe_allow_html=True)
                high_bp = _render_yes_no_row("HighBP", "Ever told you have high blood pressure?")
                high_chol = _render_yes_no_row("HighChol", "Ever told you have high cholesterol?")
                chol_check = _render_yes_no_row("CholCheck", "Cholesterol checked in the last 5 years?")
                diabetes = _render_select_row("Diabetes", "Diabetes status", DIABETES_MAP)
                stroke = _render_yes_no_row("Stroke", "Ever had a stroke?")
                gen_hlth = _render_select_row("GenHlth", "General health", GEN_HLTH_MAP)
                diff_walk = _render_yes_no_row("DiffWalk", "Serious difficulty walking or climbing stairs?")

            # Card 3: Daily lifestyle and access
            with st.container(key="card_life"):
                st.markdown(LIFE_HEADING_HTML, unsafe_allow_html=True)
                smoker = _render_yes_no_row("Smoker", "Smoked at least 100 cigarettes in your life?")
                phys_act = _render_yes_no_row("PhysActivity", "Any physical activity in the past 30 days?")
                fruits = _render_yes_no_row("Fruits", "Eat fruit at least once a day?")
                veggies = _render_yes_no_row("Veggies", "Eat vegetables at least once a day?")
                heavy_alc = _render_yes_no_row("HvyAlcoholConsump", "Heavy drinker?")
                ment_hlth = _render_slider_row("MentHlth", "Days of poor mental health (past 30)")
                phys_hlth = _render_slider_row("PhysHlth", "Days of poor physical health (past 30)")
                any_hc = _render_yes_no_row("AnyHealthcare", "Have any health coverage?")
                no_doc = _render_yes_no_row("NoDocbcCost", "Skipped a doctor visit because of cost?")

        raw_inputs = {
            "HighBP": high_bp,
            "HighChol": high_chol,
            "CholCheck": chol_check,
            "BMI": bmi_val,
            "Smoker": smoker,
            "Stroke": stroke,
            "Diabetes": diabetes,
            "PhysActivity": phys_act,
            "Fruits": fruits,
            "Veggies": veggies,
            "HvyAlcoholConsump": heavy_alc,
            "AnyHealthcare": any_hc,
            "NoDocbcCost": no_doc,
            "GenHlth": gen_hlth,
            "MentHlth": ment_hlth,
            "PhysHlth": phys_hlth,
            "DiffWalk": diff_walk,
            "Sex": sex_val,
            "Age": age_val,
            "Education": edu_val,
            "Income": inc_val,
        }

        st.session_state["saved_profile"] = dict(raw_inputs)
        st.session_state["saved_bmi_ui"]["bmi_mode_toggle"] = bmi_mode
        for _k in ("bmi_unit_system", "height_cm", "weight_kg", "height_ft", "height_in", "weight_lbs"):
            if _k in st.session_state:
                st.session_state["saved_bmi_ui"][_k] = st.session_state[_k]

        input_df, input_errors = validate_user_inputs(raw_inputs)

        # Sticky right column
        with st.container(key="cc_rside"):
            if input_errors or input_df is None:
                with st.container(key="card_result"):
                    st.markdown("<h2>Your result</h2>", unsafe_allow_html=True)
                    for err in input_errors:
                        st.error(err)
                return

            prob = float(cal_pipeline.predict_proba(input_df)[0, 1])

            with st.container(key="card_result"):
                st.markdown(
                    build_result_card_html(
                        prob=prob,
                        threshold=threshold,
                        dataset_prev=dataset_prev,
                        subtitle_tag="Calibrated model",
                    ),
                    unsafe_allow_html=True,
                )

            factors = explain_prediction(base_pipeline, input_df, top_k=4)
            with st.container(key="card_drivers"):
                st.markdown(build_drivers_card_html(factors), unsafe_allow_html=True)

            shifts = compute_what_if_shifts(cal_pipeline, input_df, prob)
            with st.container(key="card_whatif"):
                st.markdown(build_whatif_card_html(shifts), unsafe_allow_html=True)

            with st.expander("About this score & preventive health notes", expanded=False):
                st.markdown(
                    """
                    - **Survey history, not prognosis:** The model estimates how closely a profile resembles 2015 CDC BRFSS respondents who reported coronary heart disease or a heart attack.
                    - **Consequence inputs:** `Stroke`, `DiffWalk`, `GenHlth`, and `PhysHlth` may partly reflect existing heart disease rather than causes.
                    - **General wellness (separate from model output):** Regular moderate aerobic activity, a fruit- and vegetable-rich diet, routine blood pressure/cholesterol/glucose checks, and prompt clinical care for chest discomfort or shortness of breath support cardiovascular health.
                    """
                )


def render_eda_tab() -> None:
    """Render Tab 2: Dataset Insights (EDA) in matching teal card styling."""
    render_disclaimer_strip(MANDATORY_DISCLAIMER)

    df = load_eda_dataframe()
    if df is None:
        st.info(
            f"Dataset CSV not found at `{DATA_PATH}`. "
            "Place `heart_disease_health_indicators_BRFSS2015.csv` in `data/` to view Dataset Insights. "
            "Predictor and Evaluation remain fully functional."
        )
        return

    with st.container(key="cc_grid3_kpis"):
        st.markdown(
            f'<div class="cc-metric-card"><div class="cc-metric-label">Survey respondents</div>'
            f'<div class="cc-metric-value">{len(df):,}</div></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="cc-metric-card"><div class="cc-metric-label">Reported history rate</div>'
            f'<div class="cc-metric-value">{df[TARGET_COL].mean() * 100:.2f}%</div></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="cc-metric-card"><div class="cc-metric-label">Exact duplicate rows</div>'
            f'<div class="cc-metric-value">{int(df.duplicated().sum()):,}</div></div>',
            unsafe_allow_html=True,
        )

    # Chart 1: Prevalence by age group
    age_df = (
        df.groupby("Age", as_index=False)[TARGET_COL]
        .mean()
        .assign(
            AgeLabel=lambda d: d["Age"].map(AGE_MAP),
            PrevalencePct=lambda d: d[TARGET_COL] * 100.0,
        )
    )
    fig_age = px.bar(
        age_df,
        x="AgeLabel",
        y="PrevalencePct",
        title="Reported heart disease / attack prevalence by age group",
        labels={"AgeLabel": "Age group", "PrevalencePct": "Prevalence (%)"},
        color_discrete_sequence=[TEAL_PLOTLY_PALETTE[3]],
    )
    apply_teal_plotly_layout(fig_age, height=340)

    # Chart 2: BMI distribution by outcome
    bins = np.arange(12, 62, 1)
    bin_centers = (bins[:-1] + bins[1:]) / 2.0
    fig_bmi = go.Figure()
    for outcome_val, label, color in [
        (0, "No reported history", TEAL_PLOTLY_PALETTE[1]),
        (1, "Reported history", TEAL_PLOTLY_PALETTE[4]),
    ]:
        vals = df.loc[df[TARGET_COL] == outcome_val, "BMI"].dropna().to_numpy()
        counts, _ = np.histogram(vals, bins=bins)
        pcts = (counts / max(1, len(vals))) * 100.0
        fig_bmi.add_trace(
            go.Bar(
                x=bin_centers,
                y=pcts,
                name=label,
                marker_color=color,
                opacity=0.72,
            )
        )
    fig_bmi.update_layout(
        barmode="overlay",
        title="BMI distribution by heart disease history (% of group)",
        xaxis_title="Body Mass Index (BMI)",
        yaxis_title="Percentage of respondents (%)",
    )
    apply_teal_plotly_layout(fig_bmi, height=340)

    with st.container(key="cc_grid2_eda1"):
        with st.container(key="eda_card_age"):
            st.plotly_chart(fig_age, use_container_width=True, theme=None, config={"displayModeBar": False})
        with st.container(key="eda_card_bmi"):
            st.plotly_chart(fig_bmi, use_container_width=True, theme=None, config={"displayModeBar": False})

    # Chart 3: Smoking & General health
    smoker_df = (
        df.groupby("Smoker", as_index=False)[TARGET_COL]
        .mean()
        .assign(
            Status=lambda d: d["Smoker"].map({0: "Never smoked 100+ cigarettes", 1: "Smoked 100+ cigarettes"}),
            PrevalencePct=lambda d: d[TARGET_COL] * 100.0,
        )
    )
    fig_smoker = px.bar(
        smoker_df,
        x="Status",
        y="PrevalencePct",
        title="Prevalence by lifetime smoking status",
        labels={"Status": "Smoking history", "PrevalencePct": "Prevalence (%)"},
        color="Status",
        color_discrete_map={
            "Never smoked 100+ cigarettes": TEAL_PLOTLY_PALETTE[2],
            "Smoked 100+ cigarettes": TEAL_PLOTLY_PALETTE[4],
        },
    )
    fig_smoker.update_layout(showlegend=False)
    apply_teal_plotly_layout(fig_smoker, height=340)

    gh_df = (
        df.groupby("GenHlth", as_index=False)[TARGET_COL]
        .mean()
        .assign(
            Rating=lambda d: d["GenHlth"].map(GEN_HLTH_MAP),
            PrevalencePct=lambda d: d[TARGET_COL] * 100.0,
        )
    )
    fig_gh = px.bar(
        gh_df,
        x="Rating",
        y="PrevalencePct",
        title="Prevalence by self-rated general health",
        labels={"Rating": "General health rating", "PrevalencePct": "Prevalence (%)"},
        color="Rating",
        color_discrete_sequence=TEAL_PLOTLY_PALETTE,
    )
    fig_gh.update_layout(showlegend=False)
    apply_teal_plotly_layout(fig_gh, height=340)

    with st.container(key="cc_grid2_eda2"):
        with st.container(key="eda_card_smoker"):
            st.plotly_chart(fig_smoker, use_container_width=True, theme=None, config={"displayModeBar": False})
        with st.container(key="eda_card_gh"):
            st.plotly_chart(fig_gh, use_container_width=True, theme=None, config={"displayModeBar": False})

    # Chart 4: Feature Correlation Heatmap (teal scale)
    corr = df[[TARGET_COL] + FEATURE_COLS].corr()
    labels = ["HeartDiseaseorAttack"] + [FEATURE_SHORT_NAMES.get(c, c) for c in FEATURE_COLS]
    fig_corr = px.imshow(
        corr.values,
        x=labels,
        y=labels,
        color_continuous_scale=[
            [0.0, TEAL_PLOTLY_PALETTE[0]],
            [0.35, "#FFFFFF"],
            [0.6, TEAL_PLOTLY_PALETTE[2]],
            [0.8, TEAL_PLOTLY_PALETTE[3]],
            [1.0, TEAL_PLOTLY_PALETTE[4]],
        ],
        zmin=-0.5,
        zmax=0.5,
        title="Feature correlation heatmap (Pearson r)",
        aspect="auto",
    )
    apply_teal_plotly_layout(fig_corr, height=760)
    fig_corr.update_xaxes(tickangle=-45, tickfont={"size": 11, "color": "#0B3F46"})
    fig_corr.update_yaxes(tickfont={"size": 11, "color": "#0B3F46"})
    with st.container(key="eda_card_corr"):
        st.plotly_chart(fig_corr, use_container_width=True, theme=None, config={"displayModeBar": False})


def render_evaluation_tab(artifacts: tuple[Any, Any, dict[str, Any]] | None) -> None:
    """Render Tab 3: Model Evaluation & Methodology strictly from metrics.json."""
    render_disclaimer_strip(MANDATORY_DISCLAIMER)

    if artifacts is None:
        render_missing_models_message()
        return

    _, _, metrics = artifacts
    selected = metrics["selected_model"]
    cv_res = metrics["cv_results"]
    test_res = metrics["test_results"]
    curves = metrics["curves"]
    ds = metrics["dataset"]
    cal_chk = metrics["calibration_check"]

    rows = []
    for model_name in cv_res:
        cv_m = cv_res[model_name]
        te_m = test_res[model_name]
        rows.append(
            {
                "Model": f"{model_name} (Selected)" if model_name == selected else model_name,
                "CV ROC-AUC": f"{cv_m['cv_roc_auc']:.4f}",
                "CV PR-AUC": f"{cv_m['cv_pr_auc']:.4f}",
                "Test ROC-AUC": f"{te_m['roc_auc']:.4f}",
                "Test PR-AUC": f"{te_m['pr_auc']:.4f}",
                "Test Brier": f"{te_m['brier_score']:.4f}",
                "Threshold": f"{te_m['threshold']:.3f}",
                "Recall": f"{te_m['recall']:.4f}",
                "Precision": f"{te_m['precision']:.4f}",
                "F1": f"{te_m['f1']:.4f}",
                "F2": f"{te_m['f2']:.4f}",
                "Specificity": f"{te_m['specificity']:.4f}",
                "Accuracy*": f"{te_m['accuracy_caveat']:.4f}",
            }
        )

    with st.container(key="eval_card_table"):
        st.markdown("<h2>Model comparison (5-fold CV & untouched test set)</h2>", unsafe_allow_html=True)
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        st.markdown(
            f'<div class="muted" style="margin-top:8px">*Accuracy caveat: With {ds["test_prevalence"] * 100:.1f}% positive prevalence, '
            f'a trivial "always negative" classifier scores {(1 - ds["test_prevalence"]) * 100:.1f}% accuracy. '
            "Screening quality is evaluated using ROC-AUC, PR-AUC, Recall, F2, and Brier score.</div>",
            unsafe_allow_html=True,
        )

    # ROC & PR Curves (teal palette)
    model_colors = {
        "Logistic Regression": TEAL_PLOTLY_PALETTE[1],
        "Random Forest": TEAL_PLOTLY_PALETTE[3],
        "XGBoost": TEAL_PLOTLY_PALETTE[4],
    }
    fig_roc = go.Figure()
    fig_pr = go.Figure()
    for model_name, c_data in curves.items():
        auc_val = test_res[model_name]["roc_auc"]
        pr_val = test_res[model_name]["pr_auc"]
        width = 3.2 if model_name == selected else 2.0
        color = model_colors.get(model_name, TEAL_PLOTLY_PALETTE[3])
        fig_roc.add_trace(
            go.Scatter(
                x=c_data["roc"]["fpr"],
                y=c_data["roc"]["tpr"],
                mode="lines",
                name=f"{model_name} (AUC={auc_val:.4f})",
                line={"width": width, "color": color},
            )
        )
        fig_pr.add_trace(
            go.Scatter(
                x=c_data["pr"]["recall"],
                y=c_data["pr"]["precision"],
                mode="lines",
                name=f"{model_name} (PR-AUC={pr_val:.4f})",
                line={"width": width, "color": color},
            )
        )

    fig_roc.add_trace(
        go.Scatter(
            x=[0, 1],
            y=[0, 1],
            mode="lines",
            name="Random baseline",
            line={"dash": "dash", "color": TEAL_PLOTLY_PALETTE[0]},
        )
    )
    fig_roc.update_layout(
        title="ROC curves (untouched test set)",
        xaxis_title="False positive rate",
        yaxis_title="True positive rate (Recall)",
    )
    apply_teal_plotly_layout(fig_roc, height=360)

    fig_pr.add_hline(
        y=ds["test_prevalence"],
        line_dash="dash",
        line_color=TEAL_PLOTLY_PALETTE[0],
        annotation_text=f"Baseline prevalence ({ds['test_prevalence']:.3f})", annotation_font_color="#105F68",
    )
    fig_pr.update_layout(
        title="Precision-recall curves (untouched test set)",
        xaxis_title="Recall",
        yaxis_title="Precision",
    )
    apply_teal_plotly_layout(fig_pr, height=360)

    with st.container(key="cc_grid2_eval1"):
        with st.container(key="eval_card_roc"):
            st.plotly_chart(fig_roc, use_container_width=True, theme=None, config={"displayModeBar": False})
        with st.container(key="eval_card_pr"):
            st.plotly_chart(fig_pr, use_container_width=True, theme=None, config={"displayModeBar": False})

    # Confusion Matrix & Calibration Curve
    sel_cm = test_res[selected]["confusion_matrix"]
    fig_cm = px.imshow(
        sel_cm,
        x=["Predicted Low", "Predicted Elevated"],
        y=["Actual Negative (0)", "Actual Positive (1)"],
        text_auto=",d",
        color_continuous_scale=["#EEF8F7"] + TEAL_PLOTLY_PALETTE,
        title=f"Confusion matrix — {selected} (threshold = {metrics['threshold']:.3f})",
    )
    fig_cm.update_layout(coloraxis_showscale=False)
    apply_teal_plotly_layout(fig_cm, height=350)

    rel_data = curves[selected]["reliability"]
    fig_cal = go.Figure()
    fig_cal.add_trace(
        go.Scatter(
            x=rel_data["prob_pred"],
            y=rel_data["prob_true"],
            mode="lines+markers",
            name=f"{selected} ({metrics['calibration_method']})",
            line={"color": TEAL_PLOTLY_PALETTE[4], "width": 2.8},
            marker={"size": 8, "color": TEAL_PLOTLY_PALETTE[3]},
        )
    )
    fig_cal.add_trace(
        go.Scatter(
            x=[0, 1],
            y=[0, 1],
            mode="lines",
            name="Perfect calibration",
            line={"dash": "dash", "color": TEAL_PLOTLY_PALETTE[1]},
        )
    )
    fig_cal.update_layout(
        title="Calibration (reliability) curve on test set",
        xaxis_title="Mean predicted probability",
        yaxis_title="Observed positive fraction",
    )
    apply_teal_plotly_layout(fig_cal, height=350)

    status_label = "PASS" if cal_chk["within_1_5_pp"] else "WARNING"
    with st.container(key="cc_grid2_eval2"):
        with st.container(key="eval_card_cm"):
            st.plotly_chart(fig_cm, use_container_width=True, theme=None, config={"displayModeBar": False})
        with st.container(key="eval_card_cal"):
            st.plotly_chart(fig_cal, use_container_width=True, theme=None, config={"displayModeBar": False})
            st.markdown(
                f'<div class="muted">Calibration check (<b>{status_label}</b>): Mean test predicted probability = '
                f'<b>{cal_chk["mean_test_prob"] * 100:.2f}%</b> vs. test prevalence = '
                f'<b>{cal_chk["test_prevalence"] * 100:.2f}%</b> '
                f'(difference = {cal_chk["diff_percentage_points"]:.2f} pp; target &le; 1.50 pp).</div>',
                unsafe_allow_html=True,
            )

    # Feature Importances
    imp_df = pd.DataFrame(metrics["feature_importances"][:15]).iloc[::-1]
    fig_imp = px.bar(
        imp_df,
        x="importance",
        y="label",
        orientation="h",
        title=f"Top global feature importances — {selected}",
        labels={"importance": "Normalized importance", "label": "Feature"},
        color_discrete_sequence=[TEAL_PLOTLY_PALETTE[3]],
    )
    apply_teal_plotly_layout(fig_imp, height=440)
    with st.container(key="eval_card_imp"):
        st.plotly_chart(fig_imp, use_container_width=True, theme=None, config={"displayModeBar": False})

    # Methodology & Limitations
    fe_status = "Kept" if metrics["use_engineered_features"] else "Dropped (< 0.002 CV ROC-AUC gain)"
    with st.container(key="cc_grid2_eval3"):
        with st.container(key="eval_card_method"):
            st.markdown("<h2>Methodology</h2>", unsafe_allow_html=True)
            st.markdown(
                f"""
                - **Dataset:** CDC BRFSS 2015 Heart Disease Health Indicators (**{ds['n_rows']:,}** rows, **{ds['n_features']}** input features, **{ds['prevalence'] * 100:.2f}%** positive prevalence).
                - **Duplicate rows:** **{ds['n_duplicates']:,}** exact duplicate rows were detected and **retained** (distinct respondents can share answers).
                - **Data splits:** Stratified 80/20 train/test split (**{ds['train_rows']:,}** train / **{ds['test_rows']:,}** untouched test); train split subdivided 75/25 (**{ds['fit_rows']:,}** fit / **{ds['cal_rows']:,}** calibration).
                - **Imbalance handling:** Class weighting (`class_weight='balanced'` / `scale_pos_weight`) only; SMOTE avoided to prevent overhead and leakage.
                - **Engineered features check:** {fe_status}.
                - **Calibration & threshold:** **{metrics['calibration_method'].capitalize()}** calibration on the held-out calibration split, followed by **F2-maximizing threshold** selection (**{metrics['threshold']:.3f}**) to prioritize recall.
                - **Reproducibility:** `random_state = {metrics['random_state']}`.
                """
            )
        with st.container(key="eval_card_limits"):
            st.markdown("<h2>Limitations & ethical considerations</h2>", unsafe_allow_html=True)
            st.markdown(
                """
                - **Self-reported 2015 survey data:** Subject to recall bias and demographic shifts since 2015.
                - **History, not future risk:** Models *past or existing* self-reported coronary heart disease or heart attack, not future incident prediction.
                - **Reverse-causality / consequence inputs:** `Stroke`, `DiffWalk`, `GenHlth`, and `PhysHlth` can be consequences of heart disease rather than causes.
                - **Associations, not causal effects:** Model weights and what-if comparisons reflect survey cohort correlations, not clinical treatment effects.
                - **Fairness & socioeconomic variables:** `Income`, `Education`, and `Sex` are retained per the BRFSS 2015 schema; access disparities can influence predictions.
                - **Not clinically validated:** Academic prototype only; must not guide medical decisions.
                """
            )


def main() -> None:
    """Application entrypoint."""
    init_profile_state()
    active_tab = st.session_state["active_tab"]
    inject_theme_css(active_tab)
    render_leaves()

    artifacts = load_artifacts()

    with st.container(key="cc_frame"):
        with st.container(key="cc_side"):
            st.markdown(SIDE_LOGO_SVG, unsafe_allow_html=True)
            st.button("Predictor", key="nav_predictor", on_click=set_active_tab, args=("predictor",))
            st.button("Insights", key="nav_insights", on_click=set_active_tab, args=("insights",))
            st.button("Evaluation", key="nav_evaluation", on_click=set_active_tab, args=("evaluation",))

        with st.container(key="cc_main"):
            with st.container(key="cc_mobilenav"):
                st.button("Predictor", key="mnav_predictor", on_click=set_active_tab, args=("predictor",))
                st.button("Insights", key="mnav_insights", on_click=set_active_tab, args=("insights",))
                st.button("Evaluation", key="mnav_evaluation", on_click=set_active_tab, args=("evaluation",))

            render_header()

            if active_tab == "predictor":
                render_predictor_tab(artifacts)
            elif active_tab == "insights":
                render_eda_tab()
            else:
                render_evaluation_tab(artifacts)


if __name__ == "__main__":
    main()