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
    FEATURE_LABELS,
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

# ---------------------------------------------------------------------------
# Palette constants (minimal clinical dashboard)
# ---------------------------------------------------------------------------
PALETTE = {
    "bg": "#F5F7FA",
    "card": "#FFFFFF",
    "border": "#E5E7EB",
    "text": "#111827",
    "muted": "#6B7280",
    "accent": "#2563EB",
    "low_bg": "#ECFDF5",
    "low_text": "#059669",
    "elevated_bg": "#FEF2F2",
    "elevated_text": "#DC2626",
    "disclaimer_bg": "#FFFBEB",
    "disclaimer_border": "#FDE68A",
    "disclaimer_text": "#92400E",
}

st.set_page_config(
    page_title="CardioCheck AI",
    page_icon="❤️",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def inject_custom_css() -> None:
    """Apply clean clinical dashboard styling and sticky/mobile-first result placement."""
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-color: {PALETTE["bg"]};
            color: {PALETTE["text"]};
        }}
        .block-container {{
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            max-width: 1320px;
        }}
        .disclaimer-strip {{
            background-color: {PALETTE["disclaimer_bg"]};
            border: 1px solid {PALETTE["disclaimer_border"]};
            color: {PALETTE["disclaimer_text"]};
            padding: 0.75rem 1rem;
            border-radius: 8px;
            font-size: 0.92rem;
            font-weight: 500;
            margin-bottom: 1rem;
        }}
        .clinical-card {{
            background-color: {PALETTE["card"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 10px;
            padding: 1.15rem 1.25rem;
            margin-bottom: 1rem;
        }}
        .section-heading {{
            font-size: 1.05rem;
            font-weight: 600;
            color: {PALETTE["text"]};
            margin-bottom: 0.35rem;
        }}
        .muted-note {{
            color: {PALETTE["muted"]};
            font-size: 0.88rem;
        }}
        .badge-low {{
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            background-color: {PALETTE["low_bg"]};
            color: {PALETTE["low_text"]};
            border: 1px solid #A7F3D0;
            padding: 0.35rem 0.85rem;
            border-radius: 999px;
            font-weight: 700;
            font-size: 0.95rem;
        }}
        .badge-elevated {{
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            background-color: {PALETTE["elevated_bg"]};
            color: {PALETTE["elevated_text"]};
            border: 1px solid #FECACA;
            padding: 0.35rem 0.85rem;
            border-radius: 999px;
            font-weight: 700;
            font-size: 0.95rem;
        }}
        .prob-hero {{
            font-size: 2.35rem;
            font-weight: 700;
            color: {PALETTE["text"]};
            line-height: 1.1;
            margin: 0.4rem 0;
        }}
        .factor-row {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.45rem 0.65rem;
            border-radius: 6px;
            border: 1px solid {PALETTE["border"]};
            margin-bottom: 0.4rem;
            font-size: 0.9rem;
            background: #FAFAFA;
        }}
        .factor-raises {{
            color: {PALETTE["elevated_text"]};
            font-weight: 600;
        }}
        .factor-lowers {{
            color: {PALETTE["low_text"]};
            font-weight: 600;
        }}
        /* Sticky result column on desktop; stack result above inputs on mobile */
        @media (min-width: 769px) {{
            div[data-testid="stHorizontalBlock"]:has(.sticky-result-anchor) > div:nth-child(2) {{
                position: sticky;
                top: 1rem;
                align-self: flex-start;
            }}
        }}
        @media (max-width: 768px) {{
            div[data-testid="stHorizontalBlock"]:has(.sticky-result-anchor) {{
                flex-direction: column-reverse;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_disclaimer() -> None:
    """Display the mandatory disclaimer near the top of every tab."""
    st.markdown(
        f'<div class="disclaimer-strip"><strong>Disclaimer:</strong> {MANDATORY_DISCLAIMER}</div>',
        unsafe_allow_html=True,
    )


def render_meaning_callout() -> None:
    """Explain what the score means per Section 1.1."""
    with st.expander("What this score means (survey history vs. future diagnosis)", expanded=False):
        st.markdown(
            """
            - **Self-reported survey history:** The target (`HeartDiseaseorAttack`) reflects whether a survey respondent reported ever being told they had coronary heart disease or a heart attack. The score estimates how closely your profile **resembles respondents who reported that history** — it does **not** forecast future cardiac events.
            - **Consequence-type inputs:** Several inputs (`Stroke`, `DiffWalk`, `GenHlth`, `PhysHlth`) may partly be **consequences** of existing heart disease rather than causes.
            - **Association, not causation:** Patterns learned by the model represent statistical associations in 2015 CDC BRFSS survey data, not causal effects.
            """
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
    """Load the BRFSS 2015 CSV for Tab 2 EDA, returning None if missing."""
    path = Path(csv_path)
    if not path.exists():
        return None
    return pd.read_csv(path)


def render_missing_models_message() -> None:
    """Display friendly setup instructions when model artifacts are absent."""
    st.warning("Model artifacts are not yet available.")
    st.markdown(
        f"""
        <div class="clinical-card">
            <div class="section-heading">Setup Required</div>
            <p class="muted-note">
                Expected artifacts were not found in <code>{METRICS_PATH.parent}</code>:
            </p>
            <ul>
                <li><code>models/heart_disease_pipeline.joblib</code></li>
                <li><code>models/heart_disease_base_pipeline.joblib</code></li>
                <li><code>models/metrics.json</code></li>
            </ul>
            <p>To generate them:</p>
            <ol>
                <li>Place <code>heart_disease_health_indicators_BRFSS2015.csv</code> inside <code>data/</code>.</li>
                <li>Run <code>python -m src.train_model</code> from the project root.</li>
                <li>Refresh this app.</li>
            </ol>
        </div>
        """,
        unsafe_allow_html=True,
    )


def init_profile_state() -> None:
    """Initialize Streamlit session state keys for all 21 inputs."""
    if "profile_initialized" not in st.session_state:
        for key, val in DEFAULT_PROFILE.items():
            st.session_state[f"inp_{key}"] = val
        st.session_state["bmi_mode"] = "Direct entry"
        st.session_state["height_cm"] = 170.0
        st.session_state["weight_kg"] = 68.0
        st.session_state["height_ft"] = 5
        st.session_state["height_in"] = 7.0
        st.session_state["weight_lbs"] = 150.0
        st.session_state["profile_initialized"] = True


def apply_sample_profile(profile_key: str) -> None:
    """Load either the lower-risk or higher-risk sample profile into session state."""
    profile = SAMPLE_PROFILES[profile_key]
    for key, val in profile.items():
        st.session_state[f"inp_{key}"] = val
    st.session_state["bmi_mode"] = "Direct entry"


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
        for delta in (3.0, 5.0):
            target_bmi = round(max(12.0, current_bmi - delta), 1)
            if target_bmi < current_bmi:
                scenarios.append(("BMI", f"BMI lower by {current_bmi - target_bmi:.0f} points (to {target_bmi:.1f})", target_bmi))

    if int(row["PhysActivity"]) == 0:
        scenarios.append(("PhysActivity", "Regular physical activity in past 30 days (Yes)", 1.0))
    if int(row["Fruits"]) == 0:
        scenarios.append(("Fruits", "Daily fruit intake (Yes)", 1.0))
    if int(row["Veggies"]) == 0:
        scenarios.append(("Veggies", "Daily vegetable intake (Yes)", 1.0))
    if int(row["HvyAlcoholConsump"]) == 1:
        scenarios.append(("HvyAlcoholConsump", "Not a heavy drinker (No)", 0.0))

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


def build_gauge_chart(prob_pct: float, threshold_pct: float, is_elevated: bool) -> go.Figure:
    """Create a minimal Plotly gauge showing calibrated probability and threshold marker."""
    bar_color = PALETTE["elevated_text"] if is_elevated else PALETTE["low_text"]
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=prob_pct,
            number={"suffix": "%", "valueformat": ".1f", "font": {"size": 28, "color": PALETTE["text"]}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": PALETTE["muted"]},
                "bar": {"color": bar_color, "thickness": 0.32},
                "bgcolor": "#F3F4F6",
                "borderwidth": 1,
                "bordercolor": PALETTE["border"],
                "steps": [
                    {"range": [0, threshold_pct], "color": "#ECFDF5"},
                    {"range": [threshold_pct, 100], "color": "#FEF2F2"},
                ],
                "threshold": {
                    "line": {"color": PALETTE["accent"], "width": 3},
                    "thickness": 0.85,
                    "value": threshold_pct,
                },
            },
        )
    )
    fig.update_layout(
        height=210,
        margin=dict(l=20, r=20, t=20, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        font={"color": PALETTE["text"]},
    )
    return fig


def render_predictor_tab(artifacts: tuple[Any, Any, dict[str, Any]] | None) -> None:
    """Render Tab 1: Risk Predictor."""
    render_disclaimer()
    render_meaning_callout()

    init_profile_state()

    if artifacts is None:
        render_missing_models_message()
        return

    cal_pipeline, base_pipeline, metrics = artifacts
    threshold = float(metrics["threshold"])
    dataset_prev = float(metrics["dataset"]["prevalence"])

    col_inputs, col_result = st.columns([1.35, 1.0], gap="large")

    with col_inputs:
        st.markdown('<div class="section-heading">Quick Sample Profiles</div>', unsafe_allow_html=True)
        btn_c1, btn_c2, _ = st.columns([1, 1, 1.2])
        with btn_c1:
            st.button(
                "Load Lower-Risk Sample",
                use_container_width=True,
                on_click=apply_sample_profile,
                args=("lower_risk",),
            )
        with btn_c2:
            st.button(
                "Load Higher-Risk Sample",
                use_container_width=True,
                on_click=apply_sample_profile,
                args=("higher_risk",),
            )

        # 1. Demographics and Body Metrics
        with st.container(border=True):
            st.markdown("### 1. Demographics and Body Metrics")
            d1, d2 = st.columns(2)
            with d1:
                age_val = st.selectbox(
                    FEATURE_LABELS["Age"],
                    options=list(AGE_MAP.keys()),
                    format_func=lambda k: AGE_MAP[k],
                    key="inp_Age",
                )
                edu_val = st.selectbox(
                    FEATURE_LABELS["Education"],
                    options=list(EDUCATION_MAP.keys()),
                    format_func=lambda k: EDUCATION_MAP[k],
                    key="inp_Education",
                )
            with d2:
                sex_val = st.selectbox(
                    FEATURE_LABELS["Sex"],
                    options=list(SEX_MAP.keys()),
                    format_func=lambda k: SEX_MAP[k],
                    key="inp_Sex",
                )
                inc_val = st.selectbox(
                    FEATURE_LABELS["Income"],
                    options=list(INCOME_MAP.keys()),
                    format_func=lambda k: INCOME_MAP[k],
                    key="inp_Income",
                )

            bmi_mode = st.radio(
                "BMI Input Method",
                options=["Direct entry", "Metric calculator (cm / kg)", "Imperial calculator (ft/in / lbs)"],
                horizontal=True,
                key="bmi_mode",
            )
            if bmi_mode == "Direct entry":
                bmi_val = st.number_input(
                    FEATURE_LABELS["BMI"],
                    step=0.5,
                    format="%.1f",
                    key="inp_BMI",
                    help="Allowed range: 12 to 98. Values outside 15–60 trigger an extreme-value warning.",
                )
            elif bmi_mode == "Metric calculator (cm / kg)":
                bc1, bc2 = st.columns(2)
                with bc1:
                    h_cm = st.number_input("Height (cm)", min_value=50.0, max_value=260.0, step=1.0, key="height_cm")
                with bc2:
                    w_kg = st.number_input("Weight (kg)", min_value=20.0, max_value=350.0, step=0.5, key="weight_kg")
                bmi_val = round(w_kg / ((h_cm / 100.0) ** 2), 1)
                st.caption(f"Calculated BMI: **{bmi_val:.1f}**")
            else:
                bc1, bc2, bc3 = st.columns(3)
                with bc1:
                    h_ft = st.number_input("Height (ft)", min_value=2, max_value=8, step=1, key="height_ft")
                with bc2:
                    h_in = st.number_input("Height (in)", min_value=0.0, max_value=11.9, step=0.5, key="height_in")
                with bc3:
                    w_lbs = st.number_input("Weight (lbs)", min_value=50.0, max_value=750.0, step=1.0, key="weight_lbs")
                total_in = max(1.0, (h_ft * 12.0) + h_in)
                bmi_val = round((w_lbs / (total_in ** 2)) * 703.0, 1)
                st.caption(f"Calculated BMI: **{bmi_val:.1f}**")

            if BMI_WARN_RANGE[0] <= bmi_val <= BMI_WARN_RANGE[1]:
                pass
            elif 12.0 <= bmi_val <= 98.0:
                st.warning(
                    f"BMI ({bmi_val:.1f}) is outside the typical range ({BMI_WARN_RANGE[0]:.0f}–{BMI_WARN_RANGE[1]:.0f}). "
                    "Please verify your entry."
                )

        # 2. Medical History
        with st.container(border=True):
            st.markdown("### 2. Medical History")
            m1, m2 = st.columns(2)
            with m1:
                high_bp = st.selectbox(
                    FEATURE_LABELS["HighBP"],
                    options=[0, 1],
                    format_func=lambda k: YES_NO_MAP[k],
                    key="inp_HighBP",
                )
                high_chol = st.selectbox(
                    FEATURE_LABELS["HighChol"],
                    options=[0, 1],
                    format_func=lambda k: YES_NO_MAP[k],
                    key="inp_HighChol",
                )
                chol_check = st.selectbox(
                    FEATURE_LABELS["CholCheck"],
                    options=[0, 1],
                    format_func=lambda k: YES_NO_MAP[k],
                    key="inp_CholCheck",
                    help="Whether your cholesterol was tested in the past 5 years (not your lab result).",
                )
                diabetes = st.selectbox(
                    FEATURE_LABELS["Diabetes"],
                    options=list(DIABETES_MAP.keys()),
                    format_func=lambda k: DIABETES_MAP[k],
                    key="inp_Diabetes",
                )
            with m2:
                stroke = st.selectbox(
                    FEATURE_LABELS["Stroke"],
                    options=[0, 1],
                    format_func=lambda k: YES_NO_MAP[k],
                    key="inp_Stroke",
                )
                gen_hlth = st.selectbox(
                    FEATURE_LABELS["GenHlth"],
                    options=list(GEN_HLTH_MAP.keys()),
                    format_func=lambda k: GEN_HLTH_MAP[k],
                    key="inp_GenHlth",
                )
                diff_walk = st.selectbox(
                    FEATURE_LABELS["DiffWalk"],
                    options=[0, 1],
                    format_func=lambda k: YES_NO_MAP[k],
                    key="inp_DiffWalk",
                )

        # 3. Daily Lifestyle and Access
        with st.container(border=True):
            st.markdown("### 3. Daily Lifestyle and Access")
            l1, l2 = st.columns(2)
            with l1:
                smoker = st.selectbox(
                    FEATURE_LABELS["Smoker"],
                    options=[0, 1],
                    format_func=lambda k: YES_NO_MAP[k],
                    key="inp_Smoker",
                )
                phys_act = st.selectbox(
                    FEATURE_LABELS["PhysActivity"],
                    options=[0, 1],
                    format_func=lambda k: YES_NO_MAP[k],
                    key="inp_PhysActivity",
                )
                fruits = st.selectbox(
                    FEATURE_LABELS["Fruits"],
                    options=[0, 1],
                    format_func=lambda k: YES_NO_MAP[k],
                    key="inp_Fruits",
                )
                veggies = st.selectbox(
                    FEATURE_LABELS["Veggies"],
                    options=[0, 1],
                    format_func=lambda k: YES_NO_MAP[k],
                    key="inp_Veggies",
                )
                heavy_alc = st.selectbox(
                    FEATURE_LABELS["HvyAlcoholConsump"],
                    options=[0, 1],
                    format_func=lambda k: YES_NO_MAP[k],
                    key="inp_HvyAlcoholConsump",
                )
            with l2:
                ment_hlth = st.slider(
                    FEATURE_LABELS["MentHlth"],
                    min_value=0,
                    max_value=30,
                    step=1,
                    key="inp_MentHlth",
                )
                phys_hlth = st.slider(
                    FEATURE_LABELS["PhysHlth"],
                    min_value=0,
                    max_value=30,
                    step=1,
                    key="inp_PhysHlth",
                )
                any_hc = st.selectbox(
                    FEATURE_LABELS["AnyHealthcare"],
                    options=[0, 1],
                    format_func=lambda k: YES_NO_MAP[k],
                    key="inp_AnyHealthcare",
                )
                no_doc = st.selectbox(
                    FEATURE_LABELS["NoDocbcCost"],
                    options=[0, 1],
                    format_func=lambda k: YES_NO_MAP[k],
                    key="inp_NoDocbcCost",
                )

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

    input_df, input_errors = validate_user_inputs(raw_inputs)

    with col_result:
        st.markdown('<span class="sticky-result-anchor"></span>', unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown("### Screening Estimate")

            if input_errors or input_df is None:
                for err in input_errors:
                    st.error(err)
                return

            prob = float(cal_pipeline.predict_proba(input_df)[0, 1])
            prob_pct = prob * 100.0
            threshold_pct = threshold * 100.0
            prev_pct = dataset_prev * 100.0
            ratio = prob / dataset_prev if dataset_prev > 0 else 0.0
            is_elevated = prob >= threshold

            if is_elevated:
                st.markdown('<span class="badge-elevated">&#9888; Elevated</span>', unsafe_allow_html=True)
            else:
                st.markdown('<span class="badge-low">&#10003; Low</span>', unsafe_allow_html=True)

            st.markdown(f'<div class="prob-hero">{prob_pct:.1f}%</div>', unsafe_allow_html=True)
            st.caption(
                f"Estimated resemblance to respondents reporting heart disease/attack history. "
                f"Elevated means above the screening threshold of **{threshold_pct:.1f}%**, "
                f"tuned to catch most true cases."
            )

            st.plotly_chart(
                build_gauge_chart(prob_pct, threshold_pct, is_elevated),
                use_container_width=True,
                config={"displayModeBar": False},
            )

            st.info(
                f"**Dataset average:** {prev_pct:.1f}% &nbsp;|&nbsp; "
                f"**Relative to average:** {ratio:.2f}× dataset average"
            )

            st.markdown("#### Top Factors Driving This Score")
            st.caption("Ranked by magnitude on the uncalibrated model scale (direction only).")
            factors = explain_prediction(base_pipeline, input_df, top_k=4)
            for fac in factors:
                if fac["direction"] == "raises":
                    dir_html = '<span class="factor-raises">&#9650; Raises score</span>'
                else:
                    dir_html = '<span class="factor-lowers">&#9660; Lowers score</span>'
                st.markdown(
                    f'<div class="factor-row"><span>{fac["label"]}</span>{dir_html}</div>',
                    unsafe_allow_html=True,
                )

            st.markdown("#### What could shift this?")
            st.caption("Modifiable lifestyle factors only (associations in survey data, not causal forecasts).")
            shifts = compute_what_if_shifts(cal_pipeline, input_df, prob)
            lower_shifts = [s for s in shifts if s["diff_pp"] > 0.05]
            if lower_shifts:
                for item in lower_shifts:
                    st.markdown(
                        f"- **{item['description']}**: In this dataset, profiles with this habit tend to score "
                        f"**{item['diff_pp']:.1f} points lower** (to {item['new_prob'] * 100:.1f}%). "
                        f"*This is an association, not a prediction of what would happen to you.*"
                    )
            elif shifts:
                st.markdown(
                    "Modifying the remaining tracked lifestyle inputs produced minimal (<0.1 percentage point) change "
                    "for this specific profile."
                )
            else:
                st.markdown("All tracked modifiable lifestyle habits are already set to their lower-risk categories.")

        with st.expander("General Preventive Health Information (separate from model output)", expanded=False):
            st.markdown(
                """
                General evidence-based cardiovascular wellness habits recommended by public health bodies:
                - Aim for regular moderate aerobic activity (e.g., 150 minutes per week) as cleared by a clinician.
                - Eat a balanced diet rich in fruits, vegetables, whole grains, and limited ultra-processed foods.
                - Monitor blood pressure, cholesterol, and blood glucose during routine checkups.
                - Seek medical evaluation promptly for chest discomfort, shortness of breath, or unexplained fatigue.
                """
            )


def render_eda_tab() -> None:
    """Render Tab 2: Dataset Insights (EDA)."""
    render_disclaimer()
    render_meaning_callout()

    df = load_eda_dataframe()
    if df is None:
        st.info(
            f"Dataset CSV not found at `{DATA_PATH}`. "
            "Place `heart_disease_health_indicators_BRFSS2015.csv` in `data/` to view Dataset Insights. "
            "Tabs 1 and 3 remain fully functional."
        )
        return

    c1, c2, c3 = st.columns(3)
    c1.metric("Survey Respondents", f"{len(df):,}")
    c2.metric("Reported History Rate", f"{df[TARGET_COL].mean() * 100:.2f}%")
    c3.metric("Exact Duplicate Rows", f"{int(df.duplicated().sum()):,}")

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
        title="Reported Heart Disease / Attack Prevalence by Age Group",
        labels={"AgeLabel": "Age Group", "PrevalencePct": "Prevalence (%)"},
        color_discrete_sequence=[PALETTE["accent"]],
    )
    fig_age.update_layout(plot_bgcolor="white", paper_bgcolor="white", height=360)

    # Chart 2: BMI distribution by outcome (exact pre-binned percentages across all rows)
    bins = np.arange(12, 62, 1)
    bin_centers = (bins[:-1] + bins[1:]) / 2.0
    fig_bmi = go.Figure()
    for outcome_val, label, color in [
        (0, "No reported history", PALETTE["low_text"]),
        (1, "Reported history", PALETTE["elevated_text"]),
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
                opacity=0.6,
            )
        )
    fig_bmi.update_layout(
        barmode="overlay",
        title="BMI Distribution by Heart Disease History (% of group)",
        xaxis_title="Body Mass Index (BMI)",
        yaxis_title="Percentage of Respondents (%)",
        plot_bgcolor="white",
        paper_bgcolor="white",
        height=360,
    )

    r1_c1, r1_c2 = st.columns(2)
    with r1_c1:
        st.plotly_chart(fig_age, use_container_width=True)
    with r1_c2:
        st.plotly_chart(fig_bmi, use_container_width=True)

    # Chart 3: Prevalence by Smoker vs Non-smoker, and by General Health Rating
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
        title="Prevalence by Lifetime Smoking Status",
        labels={"Status": "Smoking History", "PrevalencePct": "Prevalence (%)"},
        color="Status",
        color_discrete_map={
            "Never smoked 100+ cigarettes": PALETTE["low_text"],
            "Smoked 100+ cigarettes": PALETTE["elevated_text"],
        },
    )
    fig_smoker.update_layout(showlegend=False, plot_bgcolor="white", paper_bgcolor="white", height=360)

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
        title="Prevalence by Self-Rated General Health",
        labels={"Rating": "General Health Rating", "PrevalencePct": "Prevalence (%)"},
        color_discrete_sequence=[PALETTE["accent"]],
    )
    fig_gh.update_layout(plot_bgcolor="white", paper_bgcolor="white", height=360)

    r2_c1, r2_c2 = st.columns(2)
    with r2_c1:
        st.plotly_chart(fig_smoker, use_container_width=True)
    with r2_c2:
        st.plotly_chart(fig_gh, use_container_width=True)

    # Chart 4: Feature Correlation Heatmap
    corr = df[[TARGET_COL] + FEATURE_COLS].corr()
    labels = ["HeartDiseaseorAttack"] + [FEATURE_SHORT_NAMES.get(c, c) for c in FEATURE_COLS]
    fig_corr = px.imshow(
        corr.values,
        x=labels,
        y=labels,
        color_continuous_scale="RdBu_r",
        zmin=-0.5,
        zmax=0.5,
        title="Feature Correlation Heatmap (Pearson r)",
        aspect="auto",
    )
    fig_corr.update_layout(height=680, paper_bgcolor="white")
    st.plotly_chart(fig_corr, use_container_width=True)


def render_evaluation_tab(artifacts: tuple[Any, Any, dict[str, Any]] | None) -> None:
    """Render Tab 3: Model Evaluation and Methodology strictly from metrics.json."""
    render_disclaimer()
    render_meaning_callout()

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

    st.markdown("### Model Comparison (5-Fold CV & Untouched Test Set)")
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
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    st.caption(
        f"*Accuracy caveat: With {ds['test_prevalence'] * 100:.1f}% positive prevalence, "
        f"a trivial 'always negative' classifier scores {(1 - ds['test_prevalence']) * 100:.1f}% accuracy. "
        "Screening quality is evaluated using ROC-AUC, PR-AUC, Recall, F2, and Brier score."
    )

    # ROC & PR Curves
    model_colors = {
        "Logistic Regression": PALETTE["muted"],
        "Random Forest": PALETTE["low_text"],
        "XGBoost": PALETTE["accent"],
    }
    fig_roc = go.Figure()
    fig_pr = go.Figure()
    for model_name, c_data in curves.items():
        auc_val = test_res[model_name]["roc_auc"]
        pr_val = test_res[model_name]["pr_auc"]
        width = 3 if model_name == selected else 1.8
        color = model_colors.get(model_name, PALETTE["accent"])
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
        go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Random baseline", line={"dash": "dash", "color": "#9CA3AF"})
    )
    fig_roc.update_layout(
        title="ROC Curves (Untouched Test Set)",
        xaxis_title="False Positive Rate",
        yaxis_title="True Positive Rate (Recall)",
        plot_bgcolor="white",
        paper_bgcolor="white",
        height=380,
    )
    fig_pr.add_hline(
        y=ds["test_prevalence"],
        line_dash="dash",
        line_color="#9CA3AF",
        annotation_text=f"Baseline prevalence ({ds['test_prevalence']:.3f})",
    )
    fig_pr.update_layout(
        title="Precision-Recall Curves (Untouched Test Set)",
        xaxis_title="Recall",
        yaxis_title="Precision",
        plot_bgcolor="white",
        paper_bgcolor="white",
        height=380,
    )

    c_roc, c_pr = st.columns(2)
    with c_roc:
        st.plotly_chart(fig_roc, use_container_width=True)
    with c_pr:
        st.plotly_chart(fig_pr, use_container_width=True)

    # Confusion Matrix & Calibration Curve
    sel_cm = test_res[selected]["confusion_matrix"]
    fig_cm = px.imshow(
        sel_cm,
        x=["Predicted Low", "Predicted Elevated"],
        y=["Actual Negative (0)", "Actual Positive (1)"],
        text_auto=",d",
        color_continuous_scale="Blues",
        title=f"Confusion Matrix — {selected} (Threshold = {metrics['threshold']:.3f})",
    )
    fig_cm.update_layout(height=360, paper_bgcolor="white", coloraxis_showscale=False)

    rel_data = curves[selected]["reliability"]
    fig_cal = go.Figure()
    fig_cal.add_trace(
        go.Scatter(
            x=rel_data["prob_pred"],
            y=rel_data["prob_true"],
            mode="lines+markers",
            name=f"{selected} ({metrics['calibration_method']})",
            line={"color": PALETTE["accent"], "width": 2.5},
            marker={"size": 8},
        )
    )
    fig_cal.add_trace(
        go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Perfect calibration", line={"dash": "dash", "color": "#9CA3AF"})
    )
    fig_cal.update_layout(
        title="Calibration (Reliability) Curve on Test Set",
        xaxis_title="Mean Predicted Probability",
        yaxis_title="Observed Positive Fraction",
        plot_bgcolor="white",
        paper_bgcolor="white",
        height=360,
    )

    c_cm, c_cal = st.columns(2)
    with c_cm:
        st.plotly_chart(fig_cm, use_container_width=True)
    with c_cal:
        st.plotly_chart(fig_cal, use_container_width=True)
        status_label = "PASS" if cal_chk["within_1_5_pp"] else "WARNING"
        st.caption(
            f"Calibration check ({status_label}): Mean test predicted probability = "
            f"**{cal_chk['mean_test_prob'] * 100:.2f}%** vs. test prevalence = "
            f"**{cal_chk['test_prevalence'] * 100:.2f}%** "
            f"(difference = {cal_chk['diff_percentage_points']:.2f} pp; target <= 1.50 pp)."
        )

    # Feature Importances
    imp_df = pd.DataFrame(metrics["feature_importances"][:15]).iloc[::-1]
    fig_imp = px.bar(
        imp_df,
        x="importance",
        y="label",
        orientation="h",
        title=f"Top Global Feature Importances — {selected}",
        labels={"importance": "Normalized Importance", "label": "Feature"},
        color_discrete_sequence=[PALETTE["accent"]],
    )
    fig_imp.update_layout(plot_bgcolor="white", paper_bgcolor="white", height=460)
    st.plotly_chart(fig_imp, use_container_width=True)

    # Methodology & Limitations
    m_col, l_col = st.columns(2)
    with m_col:
        with st.container(border=True):
            st.markdown("### Methodology")
            fe_status = "Kept" if metrics["use_engineered_features"] else "Dropped (< 0.002 CV ROC-AUC gain)"
            st.markdown(
                f"""
                - **Dataset:** CDC BRFSS 2015 Heart Disease Health Indicators (**{ds['n_rows']:,}** rows, **{ds['n_features']}** input features, **{ds['prevalence'] * 100:.2f}%** positive prevalence).
                - **Duplicate rows:** **{ds['n_duplicates']:,}** exact duplicate rows were detected and **retained** (as distinct survey respondents can share identical answers; note that identical profiles can appear in both train and test splits).
                - **Data splits:** Stratified 80/20 train/test split (**{ds['train_rows']:,}** train / **{ds['test_rows']:,}** untouched test). Training split was subdivided 75/25 (**{ds['fit_rows']:,}** fit / **{ds['cal_rows']:,}** calibration).
                - **Imbalance handling:** Class weighting (`class_weight='balanced'` / `scale_pos_weight`) only; SMOTE was avoided to prevent runtime overhead and leakage.
                - **Engineered features check:** {fe_status}.
                - **Calibration & threshold:** **{metrics['calibration_method'].capitalize()}** calibration on the held-out calibration split, followed by **F2-maximizing threshold** selection (**{metrics['threshold']:.3f}**) to prioritize recall.
                - **Reproducibility:** `random_state = {metrics['random_state']}`.
                """
            )

    with l_col:
        with st.container(border=True):
            st.markdown("### Limitations & Ethical Considerations")
            st.markdown(
                """
                - **Self-reported 2015 survey data:** All variables and outcomes rely on telephone survey self-reports from 2015, which are subject to recall bias and demographic shifts.
                - **History, not future risk:** The target indicates *past or existing* self-reported coronary heart disease or heart attack, not future incident prediction.
                - **Reverse-causality / consequence inputs:** `Stroke`, `DiffWalk`, `GenHlth`, and `PhysHlth` can be consequences of heart disease rather than upstream risk factors.
                - **Associations, not causal effects:** Model weights and what-if comparisons reflect statistical correlations in the survey cohort, not clinical treatment effects.
                - **Fairness & socioeconomic variables:** `Income`, `Education`, and `Sex` are retained because they are part of the BRFSS 2015 benchmark schema; socioeconomic disparities in healthcare access and diagnosis rates can influence predictions.
                - **Not clinically validated:** This academic prototype has not undergone prospective clinical validation and must not guide medical decisions.
                """
            )


def main() -> None:
    """Application entrypoint."""
    inject_custom_css()
    artifacts = load_artifacts()

    st.markdown("## CardioCheck AI")
    st.caption("Lifestyle-based cardiovascular screening prototype trained on CDC BRFSS 2015 indicators.")

    tab1, tab2, tab3 = st.tabs(
        [
            "Risk Predictor",
            "Dataset Insights (EDA)",
            "Model Evaluation & Methodology",
        ]
    )

    with tab1:
        render_predictor_tab(artifacts)
    with tab2:
        render_eda_tab()
    with tab3:
        render_evaluation_tab(artifacts)


if __name__ == "__main__":
    main()
