"""
ml/train_model.py — Train and save the Linear Regression price prediction model.

Run this once before starting the server:
    python -m ml.train_model

The trained model is saved to ml/models/price_model.pkl using joblib.
joblib is preferred over pickle for NumPy arrays — it's faster and handles
large arrays better.
"""
import os
import numpy as np
import pandas as pd
import joblib
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score

MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "price_model.pkl")

# Location codes (must match price_predictor.py)
LOCATION_CODES = {
    "mumbai": 1, "delhi": 2, "bangalore": 3, "hyderabad": 4,
    "chennai": 5, "pune": 6, "kolkata": 7, "ahmedabad": 8,
    "jaipur": 9, "surat": 10,
}

# Approximate base prices per sqft by location (INR) — realistic for India
BASE_PRICE_PER_SQFT = {
    1: 25000,  # mumbai — most expensive
    2: 15000,  # delhi
    3: 12000,  # bangalore
    4: 10000,  # hyderabad
    5: 9000,   # chennai
    6: 8500,   # pune
    7: 7000,   # kolkata
    8: 6500,   # ahmedabad
    9: 5500,   # jaipur
    10: 5000,  # surat
}


def generate_synthetic_data(n: int = 150) -> pd.DataFrame:
    """
    Generate a synthetic dataset of property features and prices.

    In a real project you'd use actual transaction data (e.g., from MagicBricks
    or 99acres). Here we use rules + noise to simulate realistic price data.
    This is fine for a portfolio project — the key is demonstrating the ML workflow.
    """
    np.random.seed(42)  # fixed seed = reproducible results

    rows = []
    for _ in range(n):
        loc_code = np.random.randint(1, 11)
        bedrooms = np.random.randint(1, 6)       # 1–5 BHK
        bathrooms = np.random.randint(1, 4)
        age_years = np.random.randint(0, 25)
        size_sqft = np.random.uniform(500, 5000)

        # Price = (size × base_rate) + bedroom premium - age discount + noise
        base = BASE_PRICE_PER_SQFT[loc_code] * size_sqft
        bedroom_premium = bedrooms * 200_000
        age_discount = age_years * 50_000
        noise = np.random.normal(0, base * 0.05)  # 5% Gaussian noise

        price = base + bedroom_premium - age_discount + noise
        price = max(price, 500_000)  # floor at 5 lakhs

        rows.append({
            "size_sqft": size_sqft,
            "bedrooms": bedrooms,
            "bathrooms": bathrooms,
            "age_years": age_years,
            "location_encoded": loc_code,
            "price": price,
        })

    return pd.DataFrame(rows)


def train_and_save():
    """
    Train a LinearRegression model on synthetic data and save it with joblib.

    Why Linear Regression?
    - Simple to explain: price = w1*size + w2*bedrooms + ... + bias
    - Coefficients are interpretable (each extra sqft adds ₹X)
    - Fast to train, fast to predict
    - Baseline model — good enough to demonstrate the concept
    """
    print("Generating synthetic training data...")
    df = generate_synthetic_data(150)

    features = ["size_sqft", "bedrooms", "bathrooms", "age_years", "location_encoded"]
    X = df[features].values
    y = df["price"].values

    # 80/20 train-test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    print("Training Linear Regression model...")
    model = LinearRegression()
    model.fit(X_train, y_train)

    # Evaluate on test set (just for logging, not hyperparameter tuning)
    y_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    print(f"  MAE: ₹{mae:,.0f}")
    print(f"  R²:  {r2:.3f}")

    # Print feature coefficients so you can explain them in interviews
    print("\nFeature coefficients (₹ change per unit):")
    for feat, coef in zip(features, model.coef_):
        print(f"  {feat:25s}: ₹{coef:,.2f}")
    print(f"  {'intercept':25s}: ₹{model.intercept_:,.2f}")

    # Save the trained model
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print(f"\nModel saved to {MODEL_PATH}")
    return model


if __name__ == "__main__":
    train_and_save()
