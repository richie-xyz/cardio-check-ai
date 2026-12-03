"""Central configuration, column schemas, value ranges, and BRFSS 2015 label maps."""

from pathlib import Path

# Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "data" / "heart_disease_health_indicators_BRFSS2015.csv"
MODELS_DIR = PROJECT_ROOT / "models"
CALIBRATED_PIPELINE_PATH = MODELS_DIR / "heart_disease_pipeline.joblib"
BASE_PIPELINE_PATH = MODELS_DIR / "heart_disease_base_pipeline.joblib"
METRICS_PATH = MODELS_DIR / "metrics.json"

# Reproducibility
RANDOM_STATE = 42

# Target and feature column schema (BRFSS 2015 Heart Disease Health Indicators)
TARGET_COL = "HeartDiseaseorAttack"

FEATURE_COLS = [
    "HighBP",
    "HighChol",
    "CholCheck",
    "BMI",
    "Smoker",
    "Stroke",
    "Diabetes",
    "PhysActivity",
    "Fruits",
    "Veggies",
    "HvyAlcoholConsump",
    "AnyHealthcare",
    "NoDocbcCost",
    "GenHlth",
    "MentHlth",
    "PhysHlth",
    "DiffWalk",
    "Sex",
    "Age",
    "Education",
    "Income",
]

EXPECTED_CSV_COLS = [TARGET_COL] + FEATURE_COLS

NUMERIC_OR_ORDINAL_TO_SCALE = [
    "BMI",
    "MentHlth",
    "PhysHlth",
    "GenHlth",
    "Age",
    "Education",
    "Income",
    "Diabetes",
]

BINARY_COLS = [
    "HighBP",
    "HighChol",
    "CholCheck",
    "Smoker",
    "Stroke",
    "PhysActivity",
    "Fruits",
    "Veggies",
    "HvyAlcoholConsump",
    "AnyHealthcare",
    "NoDocbcCost",
    "DiffWalk",
    "Sex",
]

# Allowed value ranges [min, max] for input and dataset validation
FEATURE_RANGES = {
    "HighBP": (0, 1),
    "HighChol": (0, 1),
    "CholCheck": (0, 1),
    "BMI": (12, 98),
    "Smoker": (0, 1),
    "Stroke": (0, 1),
    "Diabetes": (0, 2),
    "PhysActivity": (0, 1),
    "Fruits": (0, 1),
    "Veggies": (0, 1),
    "HvyAlcoholConsump": (0, 1),
    "AnyHealthcare": (0, 1),
    "NoDocbcCost": (0, 1),
    "GenHlth": (1, 5),
    "MentHlth": (0, 30),
    "PhysHlth": (0, 30),
    "DiffWalk": (0, 1),
    "Sex": (0, 1),
    "Age": (1, 13),
    "Education": (1, 6),
    "Income": (1, 8),
}

BMI_WARN_RANGE = (15.0, 60.0)

# Human-readable UI labels
FEATURE_LABELS = {
    "HighBP": "Ever told you have high blood pressure?",
    "HighChol": "Ever told you have high cholesterol?",
    "CholCheck": "Cholesterol checked in the last 5 years?",
    "BMI": "BMI (Body Mass Index)",
    "Smoker": "Smoked at least 100 cigarettes in your life?",
    "Stroke": "Ever had a stroke?",
    "Diabetes": "Diabetes status",
    "PhysActivity": "Any physical activity in the past 30 days (outside work)?",
    "Fruits": "Eat fruit at least once a day?",
    "Veggies": "Eat vegetables at least once a day?",
    "HvyAlcoholConsump": "Heavy drinker? (men >14, women >7 drinks/week)",
    "AnyHealthcare": "Have any health coverage?",
    "NoDocbcCost": "Skipped a doctor visit in the past year because of cost?",
    "GenHlth": "General health",
    "MentHlth": "Days of poor mental health (past 30)",
    "PhysHlth": "Days of poor physical health (past 30)",
    "DiffWalk": "Serious difficulty walking or climbing stairs?",
    "Sex": "Sex",
    "Age": "Age group",
    "Education": "Education",
    "Income": "Household income",
}

# Short readable names for SHAP / coefficient explanations and charts
FEATURE_SHORT_NAMES = {
    "HighBP": "High blood pressure history",
    "HighChol": "High cholesterol history",
    "CholCheck": "Recent cholesterol check (5 yrs)",
    "BMI": "Body Mass Index (BMI)",
    "Smoker": "Lifetime smoking (100+ cigarettes)",
    "Stroke": "Prior stroke history",
    "Diabetes": "Diabetes status",
    "PhysActivity": "Recent physical activity",
    "Fruits": "Daily fruit intake",
    "Veggies": "Daily vegetable intake",
    "HvyAlcoholConsump": "Heavy alcohol consumption",
    "AnyHealthcare": "Healthcare coverage",
    "NoDocbcCost": "Skipped doctor due to cost",
    "GenHlth": "Self-rated general health",
    "MentHlth": "Poor mental health days (30d)",
    "PhysHlth": "Poor physical health days (30d)",
    "DiffWalk": "Difficulty walking / stairs",
    "Sex": "Sex",
    "Age": "Age group",
    "Education": "Education level",
    "Income": "Household income",
    # Optional engineered features
    "BMI_x_HighBP": "Combined BMI & high blood pressure",
    "CumulativeRiskFactors": "Count of major risk conditions",
}

# Verified BRFSS 2015 Codebook Value Maps
YES_NO_MAP = {0: "No", 1: "Yes"}

SEX_MAP = {
    0: "Female",
    1: "Male",
}

DIABETES_MAP = {
    0: "No",
    1: "Pre-diabetes or borderline",
    2: "Yes (Diabetes)",
}

GEN_HLTH_MAP = {
    1: "1 — Excellent",
    2: "2 — Very good",
    3: "3 — Good",
    4: "4 — Fair",
    5: "5 — Poor",
}

AGE_MAP = {
    1: "18–24",
    2: "25–29",
    3: "30–34",
    4: "35–39",
    5: "40–44",
    6: "45–49",
    7: "50–54",
    8: "55–59",
    9: "60–64",
    10: "65–69",
    11: "70–74",
    12: "75–79",
    13: "80+",
}

# Verified against CDC BRFSS 2015 EDUCA codebook & Kaggle Heart Disease Health Indicators data card
EDUCATION_MAP = {
    1: "Never attended school / kindergarten only",
    2: "Grades 1–8 (Elementary)",
    3: "Grades 9–11 (Some high school)",
    4: "Grade 12 or GED (High school graduate)",
    5: "College 1–3 years (Some college / technical)",
    6: "College 4+ years (College graduate)",
}

# Verified against CDC BRFSS 2015 INCOME2 codebook & Kaggle Heart Disease Health Indicators data card
INCOME_MAP = {
    1: "Less than $10,000",
    2: "$10,000 to < $15,000",
    3: "$15,000 to < $20,000",
    4: "$20,000 to < $25,000",
    5: "$25,000 to < $35,000",
    6: "$35,000 to < $50,000",
    7: "$50,000 to < $75,000",
    8: "$75,000 or more",
}

# Modifiable inputs allowed in "What could shift this?" (strictly excludes Smoker, Age, Sex, Stroke, DiffWalk, GenHlth, PhysHlth)
MODIFIABLE_WHATIF_FEATURES = [
    "BMI",
    "PhysActivity",
    "Fruits",
    "Veggies",
    "HvyAlcoholConsump",
]

# Consequence-type features documented as potential outcomes of heart disease
CONSEQUENCE_FEATURES = ["Stroke", "DiffWalk", "GenHlth", "PhysHlth"]

# Sample profiles for Tab 1 quick-fill buttons
SAMPLE_PROFILES = {
    "lower_risk": {
        "Age": 2,           # 25-29
        "Sex": 0,           # Female
        "Education": 6,     # College graduate
        "Income": 7,        # $50-75k
        "BMI": 22.5,
        "HighBP": 0,
        "HighChol": 0,
        "CholCheck": 1,
        "Diabetes": 0,
        "Stroke": 0,
        "GenHlth": 1,       # Excellent
        "DiffWalk": 0,
        "Smoker": 0,
        "PhysActivity": 1,
        "Fruits": 1,
        "Veggies": 1,
        "HvyAlcoholConsump": 0,
        "MentHlth": 1,
        "PhysHlth": 0,
        "AnyHealthcare": 1,
        "NoDocbcCost": 0,
    },
    "higher_risk": {
        "Age": 12,          # 75-79
        "Sex": 1,           # Male
        "Education": 4,     # High school / GED
        "Income": 3,        # $15-20k
        "BMI": 33.0,
        "HighBP": 1,
        "HighChol": 1,
        "CholCheck": 1,
        "Diabetes": 2,      # Diabetes
        "Stroke": 1,
        "GenHlth": 5,       # Poor
        "DiffWalk": 1,
        "Smoker": 1,
        "PhysActivity": 0,
        "Fruits": 0,
        "Veggies": 0,
        "HvyAlcoholConsump": 0,
        "MentHlth": 10,
        "PhysHlth": 20,
        "AnyHealthcare": 1,
        "NoDocbcCost": 0,
    },
}

DEFAULT_PROFILE = dict(SAMPLE_PROFILES["lower_risk"])

MANDATORY_DISCLAIMER = (
    "Academic ML prototype for educational screening. "
    "Not a substitute for professional medical advice, diagnosis or treatment."
)

