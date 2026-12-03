# CardioCheck AI (v2)

Lifestyle-based cardiovascular screening prototype trained on the CDC BRFSS 2015 Heart Disease Health Indicators dataset.

> **Disclaimer:** Academic ML prototype for educational screening. Not a substitute for professional medical advice, diagnosis or treatment.

## What the Score Means

- **Self-reported survey history:** The target variable (`HeartDiseaseorAttack`) represents self-reported history of coronary heart disease or heart attack. The predicted percentage estimates how closely a profile resembles survey respondents who reported that history — it does **not** forecast future cardiac events.
- **Consequence-type inputs:** Features such as `Stroke`, `DiffWalk`, `GenHlth`, and `PhysHlth` can partly be consequences of heart disease rather than causes.
- **Associations only:** All model weights, feature attributions, and modifiable lifestyle comparisons reflect associations in 2015 survey data, not causal effects.

## Project Structure

```text
cardio-check-ai/
├── data/
│   └── heart_disease_health_indicators_BRFSS2015.csv
├── models/
│   ├── heart_disease_pipeline.joblib
│   ├── heart_disease_base_pipeline.joblib
│   └── metrics.json
├── src/
│   ├── config.py         # column lists, label maps, ranges, constants
│   ├── features.py       # optional engineered-feature transformer
│   ├── preprocess.py     # load + validate + split
│   ├── train_model.py    # compare, select, calibrate, threshold, evaluate, save
│   └── explain.py        # base-pipeline explanations (SHAP / LR coefficients)
├── tests/
│   ├── test_pipeline.py
│   └── test_app_inputs.py
├── app.py                # Streamlit clinical dashboard
├── requirements.txt      # pinned versions
└── README.md
```

## Setup

1. Create and activate a Python 3.10+ virtual environment and install pinned dependencies:

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Download the Kaggle dataset **Heart Disease Health Indicators Dataset** (`heart_disease_health_indicators_BRFSS2015.csv`, 253,680 rows) and place it at:

   ```text
   data/heart_disease_health_indicators_BRFSS2015.csv
   ```

   *(Note: If the CSV is absent, `python -m src.train_model` exits with setup instructions and never uses synthetic fallback data.)*

## Training

Run end-to-end model selection, calibration, F2 threshold tuning, and final test evaluation:

```powershell
python -m src.train_model
```

This generates:
- `models/heart_disease_pipeline.joblib` (isotonic-calibrated pipeline for probability output)
- `models/heart_disease_base_pipeline.joblib` (uncalibrated base pipeline for SHAP / coefficient explanations)
- `models/metrics.json` (all CV and untouched test-set metrics, curves, feature importances, and metadata)

## Running the App

```powershell
streamlit run app.py
```

## Running Tests

```powershell
pytest -v
```

## Evaluation Results

Selected model: **XGBoost** (highest 5-fold CV ROC-AUC = `0.8502`; isotonic calibration; F2-optimal screening threshold = `0.108` / `10.8%`). Optional engineered features were evaluated via 5-fold CV and dropped (`max delta = +0.00002 < 0.002`). Mean test predicted probability (`9.39%`) is within `0.03` percentage points of test prevalence (`9.42%`).

| Model | CV ROC-AUC | Test ROC-AUC | Test PR-AUC | Test Brier | F2 Threshold | Recall | Precision | F2 |
|---|---|---|---|---|---|---|---|---|
| Logistic Regression | 0.8474 | 0.8465 | 0.3541 | 0.0705 | 0.101 | 0.8008 | 0.2477 | 0.5536 |
| Random Forest | 0.8480 | 0.8477 | 0.3537 | 0.0704 | 0.108 | 0.8012 | 0.2460 | 0.5520 |
| **XGBoost (Selected)** | **0.8502** | **0.8497** | **0.3632** | **0.0701** | **0.108** | **0.8246** | **0.2381** | **0.5524** |

## Limitations

- **Self-reported 2015 survey data:** Subject to recall bias and demographic changes since 2015.
- **History vs. prognosis:** Models historical self-report rather than prospective risk.
- **Reverse causality:** `Stroke`, `DiffWalk`, `GenHlth`, and `PhysHlth` may reflect consequences of disease.
- **Non-causal associations:** "What could shift this?" comparisons are strictly limited to modifiable lifestyle inputs (`BMI`, `PhysActivity`, `Fruits`, `Veggies`, `HvyAlcoholConsump`) and show dataset associations, not causal predictions.
- **Fairness & clinical validity:** Includes `Income`, `Education`, and `Sex` per the BRFSS schema (which carry socioeconomic/access bias); not clinically validated.

