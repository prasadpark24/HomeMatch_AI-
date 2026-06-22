"""
ml/price_predictor.py — Linear Regression for property price prediction.

Interview explanation (2-3 sentences):
"Linear regression finds the best-fit line (hyperplane in higher dimensions)
through the training data by minimizing the sum of squared errors between
predicted and actual prices. Given a new property's features, it multiplies
each feature by its learned coefficient and sums them up to get a price estimate.
I return ±10% bounds because a single-point estimate from a small dataset
would be misleadingly precise."
"""
import os
import numpy as np
import joblib
from typing import Dict, Any
from models import PricePredictionResponse

# Path to saved model file
MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "price_model.pkl")

# Location encoding (must match the training encoding in train_model.py)
LOCATION_MAP = {
    "mumbai": 1, "delhi": 2, "bangalore": 3, "hyderabad": 4,
    "chennai": 5, "pune": 6, "kolkata": 7, "ahmedabad": 8,
    "jaipur": 9, "surat": 10,
}

# Lazy-loaded model (loaded once on first call, not at import time)
_model = None


def _load_model():
    """Load the trained model from disk. Train it if it doesn't exist yet."""
    global _model
    if _model is None:
        if not os.path.exists(MODEL_PATH):
            # Auto-train if model file is missing (e.g., first run)
            from ml.train_model import train_and_save
            train_and_save()
        _model = joblib.load(MODEL_PATH)
    return _model


def _encode_location(location: str) -> float:
    return float(LOCATION_MAP.get(location.lower().strip(), 5))


def _build_feature_vector(features: Dict[str, Any]) -> np.ndarray:
    """
    Build the feature array in the same order used during training:
    [size_sqft, bedrooms, bathrooms, age_years, location_encoded]
    """
    return np.array([[
        features.get("size_sqft", 1000),
        features.get("bedrooms", 2),
        features.get("bathrooms", 1),
        features.get("age_years", 0),
        _encode_location(features.get("location", "mumbai")),
    ]], dtype=float)


def predict_price(features: Dict[str, Any]) -> PricePredictionResponse:
    """
    Predict price for a property given its features.
    Returns point estimate + ±10% confidence range.
    """
    model = _load_model()
    X = _build_feature_vector(features)
    predicted = float(model.predict(X)[0])
    predicted = max(predicted, 0)  # price can't be negative

    low = round(predicted * 0.90, 2)
    high = round(predicted * 1.10, 2)
    point = round(predicted, 2)

    explanation = (
        f"Based on {features.get('size_sqft', 'N/A')} sqft, "
        f"{features.get('bedrooms', 'N/A')} BHK in {features.get('location', 'N/A')}, "
        f"the model estimates a fair price of ₹{point:,.0f} "
        f"(range: ₹{low:,.0f} – ₹{high:,.0f}). "
        "This is a Linear Regression estimate based on comparable properties."
    )

    return PricePredictionResponse(
        predicted_price=point,
        low_estimate=low,
        high_estimate=high,
        explanation=explanation,
    )
