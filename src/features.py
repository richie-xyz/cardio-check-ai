"""Optional engineered-feature transformer for CardioCheck AI."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

from src.config import FEATURE_COLS

ENGINEERED_COLS = ["BMI_x_HighBP", "CumulativeRiskFactors"]


class CardioFeatureEngineer(BaseEstimator, TransformerMixin):
    """Add interaction and cumulative risk features inside an sklearn Pipeline.

    Features added:
    - BMI_x_HighBP: BMI * HighBP
    - CumulativeRiskFactors: HighBP + HighChol + Smoker + Diabetes
    """

    def fit(self, X: pd.DataFrame, y=None):
        """Stateless transformer; records expected feature names."""
        self.feature_names_in_ = np.asarray(
            list(X.columns) if isinstance(X, pd.DataFrame) else FEATURE_COLS
        )
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        """Return a copy of X with engineered features appended."""
        df = X.copy() if isinstance(X, pd.DataFrame) else pd.DataFrame(X, columns=FEATURE_COLS)
        df["BMI_x_HighBP"] = df["BMI"].astype(float) * df["HighBP"].astype(float)
        df["CumulativeRiskFactors"] = (
            df["HighBP"].astype(float)
            + df["HighChol"].astype(float)
            + df["Smoker"].astype(float)
            + df["Diabetes"].astype(float)
        )
        return df

    def get_feature_names_out(self, input_features=None):
        """Return output feature names for scikit-learn introspection."""
        base = list(input_features) if input_features is not None else list(self.feature_names_in_)
        return np.asarray(base + ENGINEERED_COLS, dtype=object)

