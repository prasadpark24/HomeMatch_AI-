"""
routers/finance.py — Rule-based financial engine.
All calculations here are pure math formulas — no ML model needed.
These are the most important endpoints to be able to explain in an interview.
"""
from fastapi import APIRouter
from models import (
    LoanEligibilityRequest, LoanEligibilityResponse,
    AffordabilityRequest, AffordabilityResponse,
    RentalOffsetRequest, RentalOffsetResponse,
)
import math

router = APIRouter(prefix="/loan", tags=["Finance"])


# ── Constants (explain these in interviews) ──────────────────────────────────
LOAN_TENURE_MONTHS = 240    # 20-year home loan is standard in India
ANNUAL_INTEREST_RATE = 0.085  # 8.5% p.a. — approximate current market rate
MONTHLY_RATE = ANNUAL_INTEREST_RATE / 12


def _emi_formula(principal: float) -> float:
    """
    EMI = P * r * (1+r)^n / ((1+r)^n - 1)
    Where:
      P = principal loan amount
      r = monthly interest rate (annual rate / 12)
      n = number of monthly installments (tenure in months)

    This is the standard reducing-balance EMI formula used by all Indian banks.
    """
    if principal <= 0:
        return 0.0
    r = MONTHLY_RATE
    n = LOAN_TENURE_MONTHS
    emi = principal * r * (1 + r) ** n / ((1 + r) ** n - 1)
    return round(emi, 2)


def _credit_multiplier(credit_score: int) -> float:
    """
    Adjust max loan based on credit score.
    750+ → full eligibility (1.0x)
    650-749 → 80% eligibility
    <650 → 60% eligibility (lenders are cautious)
    """
    if credit_score >= 750:
        return 1.0
    elif credit_score >= 650:
        return 0.8
    else:
        return 0.6


@router.post("/eligibility", response_model=LoanEligibilityResponse)
def loan_eligibility(body: LoanEligibilityRequest):
    """
    Calculate how much home loan the applicant qualifies for.

    Formula (explain in interviews):
    1. Base eligibility = 60 × monthly salary
       (Banks use a rule of thumb that total EMI should not exceed
        40-50% of salary; 60x gives the loan principal for that EMI)
    2. Subtract the loan equivalent of existing EMIs from eligibility
       (Each ₹1000 of existing EMI ~reduces eligibility by ₹60,000)
    3. Multiply by credit score factor (0.6 – 1.0)
    4. Subtract down payment from property price to get actual loan needed
    """
    base_eligibility = 60 * body.salary
    existing_burden = body.existing_emi * 60   # convert EMI back to principal
    adjusted = (base_eligibility - existing_burden) * _credit_multiplier(body.credit_score)
    max_loan = max(0.0, round(adjusted, 2))

    estimated_emi = _emi_formula(max_loan)

    # Approval chance label (simple rule)
    if body.credit_score >= 750 and body.existing_emi < 0.3 * body.salary:
        chance = "High"
    elif body.credit_score >= 650:
        chance = "Medium"
    else:
        chance = "Low"

    explanation = (
        f"Based on a monthly salary of ₹{body.salary:,.0f}, "
        f"you are eligible for a loan up to ₹{max_loan:,.0f}. "
        f"This results in an estimated EMI of ₹{estimated_emi:,.0f}/month "
        f"over {LOAN_TENURE_MONTHS // 12} years at {ANNUAL_INTEREST_RATE*100:.1f}% p.a. "
        f"Your approval chance is {chance} based on your credit score of {body.credit_score}."
    )

    return LoanEligibilityResponse(
        max_loan_amount=max_loan,
        estimated_emi=estimated_emi,
        monthly_salary=body.salary,
        approval_chance=chance,
        explanation=explanation,
    )


@router.post("/affordability",
             response_model=AffordabilityResponse,
             tags=["Finance"])
def affordability(body: AffordabilityRequest):
    """
    Simple 3-bucket affordability check.

    Rules (explain in interviews):
    - EMI > 50% of salary → "Not Recommended" (leaves too little for living)
    - EMI 35-50% of salary → "Risky" (tight but manageable if no emergencies)
    - EMI < 35% of salary → "Safe" (standard financial planning guideline)

    We also check disposable income (salary - expenses - EMI) stays positive.
    """
    ratio = body.proposed_emi / body.salary if body.salary > 0 else 1.0
    disposable = body.salary - body.monthly_expenses - body.proposed_emi

    if ratio > 0.50 or disposable < 0:
        verdict = "Not Recommended"
        note = "EMI exceeds 50% of income or leaves you with negative cash flow."
    elif ratio > 0.35:
        verdict = "Risky"
        note = "EMI is between 35-50% of income. Manageable but leaves little buffer."
    else:
        verdict = "Safe"
        note = "EMI is under 35% of income. This is within healthy financial limits."

    explanation = (
        f"Your proposed EMI of ₹{body.proposed_emi:,.0f} is "
        f"{ratio*100:.1f}% of your salary (₹{body.salary:,.0f}). "
        f"After expenses (₹{body.monthly_expenses:,.0f}), "
        f"disposable income = ₹{disposable:,.0f}/month. {note}"
    )

    return AffordabilityResponse(
        verdict=verdict,
        emi_to_income_ratio=round(ratio, 4),
        disposable_income=round(disposable, 2),
        explanation=explanation,
    )


@router.post("/rental-offset",
             response_model=RentalOffsetResponse,
             tags=["Finance"])
def rental_offset(body: RentalOffsetRequest):
    """
    If you rent out part of the property, the rental income offsets your EMI.
    Effective burden = EMI - expected_rent
    Useful for buyers considering investment properties.
    """
    effective = max(0.0, body.emi - body.expected_rent)
    savings = body.emi - effective

    explanation = (
        f"Your EMI is ₹{body.emi:,.0f}/month. "
        f"With rental income of ₹{body.expected_rent:,.0f}/month, "
        f"your effective out-of-pocket burden is ₹{effective:,.0f}/month. "
        f"That's a monthly saving of ₹{savings:,.0f}."
    )

    return RentalOffsetResponse(
        effective_emi_burden=round(effective, 2),
        monthly_savings=round(savings, 2),
        explanation=explanation,
    )
