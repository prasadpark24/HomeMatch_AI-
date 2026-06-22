"""
ml/loan_predictor.py — Logistic Regression for loan approval probability.

Interview explanation (2-3 sentences):
"Logistic regression estimates the probability of a binary outcome — in this case,
loan approved (1) or denied (0). It learns a threshold in feature space from
historical data. Unlike the rule-based eligibility check, this model can capture
non-linear interactions between salary, credit score, and existing EMI
that simple thresholds miss."

This is OPTIONAL — the rule-based /loan/eligibility endpoint is the primary tool.
This model adds a probability percentage as an extra signal.
"""
import os
import numpy as np
import joblib
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "loan_model.pkl")
SCALER_PATH = os.path.join(os.path.dirname(__file__), "models", "loan_scaler.pkl")

_model = None
_scaler = None


def _generate_training_data(n: int = 200):
    """
    Synthetic loan approval data.
    Rules:
    - Higher salary → more likely approved
    - Higher credit score → more likely approved
    - Higher existing EMI ratio → less likely approved
    - Higher down payment ratio → more likely approved
    """
    np.random.seed(0)
    salaries = np.random.uniform(20000, 200000, n)
    credit_scores = np.random.randint(500, 900, n)
    existing_emi_ratios = np.random.uniform(0, 0.6, n)   # existing EMI / salary
    down_payment_ratios = np.random.uniform(0.05, 0.40, n)  # down / property price

    # Approval score (higher = more likely approved)
    score = (
        (salaries / 200000) * 30
        + (credit_scores - 500) / 400 * 40
        - existing_emi_ratios * 20
        + down_payment_ratios * 10
        + np.random.normal(0, 5, n)  # noise
    )
    labels = (score > 35).astype(int)  # threshold at 35

    X = np.column_stack([salaries, credit_scores, existing_emi_ratios, down_payment_ratios])
    return X, labels


def train_loan_model():
    """Train and save the logistic regression model."""
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score

    X, y = _generate_training_data(200)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Scale features — important for logistic regression convergence
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    model = LogisticRegression(random_state=42, max_iter=500)
    model.fit(X_train_scaled, y_train)

    acc = accuracy_score(y_test, model.predict(X_test_scaled))
    print(f"Loan model accuracy: {acc:.2%}")

    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)
    print("Loan model saved.")
    return model, scaler


def _load():
    global _model, _scaler
    if _model is None:
        if not os.path.exists(MODEL_PATH):
            train_loan_model()
        _model = joblib.load(MODEL_PATH)
        _scaler = joblib.load(SCALER_PATH)
    return _model, _scaler


def predict_approval_probability(
    salary: float,
    credit_score: int,
    existing_emi: float,
    down_payment: float,
    property_price: float,
) -> float:
    """
    Return probability (0–100%) that a loan application will be approved.

    Features:
    - salary: monthly gross salary
    - credit_score: CIBIL score
    - existing_emi: existing monthly EMI obligations
    - down_payment: amount the buyer is paying upfront
    - property_price: total property price (used to compute down payment ratio)
    """
    model, scaler = _load()

    existing_emi_ratio = existing_emi / salary if salary > 0 else 0
    down_payment_ratio = down_payment / property_price if property_price > 0 else 0

    X = np.array([[salary, credit_score, existing_emi_ratio, down_payment_ratio]])
    X_scaled = scaler.transform(X)

    # predict_proba returns [prob_denied, prob_approved]
    prob_approved = model.predict_proba(X_scaled)[0][1]
    return round(prob_approved * 100, 1)


if __name__ == "__main__":
    train_loan_model()
