"""
models.py — Pydantic schemas for request/response validation.
Pydantic automatically validates incoming JSON and gives clear error messages.
"""
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
from enum import Enum


# ── Enums ──────────────────────────────────────────────────────────────────────

class UserRole(str, Enum):
    buyer = "buyer"
    seller = "seller"

class PropertyType(str, Enum):
    apartment = "apartment"
    house = "house"
    villa = "villa"
    plot = "plot"
    independent_house = "Independent House"


# ── Auth ───────────────────────────────────────────────────────────────────────

class SignupRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: UserRole = UserRole.buyer
    salary: Optional[float] = 0.0          # monthly salary in INR
    savings: Optional[float] = 0.0
    existing_loan_emi: Optional[float] = 0.0
    credit_score: Optional[int] = 700

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    name: str
    role: str


# ── Property ───────────────────────────────────────────────────────────────────

class PropertyCreate(BaseModel):
    title: str
    price: float                            # total price in INR
    location: str                           # kept for backward compat (old data)
    city: Optional[str] = None             # e.g. "Puducherry"
    area: Optional[str] = None             # e.g. "White Town"
    bedrooms: int
    bathrooms: int
    property_type: str                      # flexible string to support generated data
    furnished: bool = False
    size_sqft: float
    age_years: int = 0
    amenities: List[str] = []
    image_urls: List[str] = []
    neighborhood_score: Optional[int] = 70  # 1-100 stub, future ML model

class PropertyResponse(BaseModel):
    id: str                                 # MongoDB _id as string
    title: str
    price: float
    location: str
    city: Optional[str] = None
    area: Optional[str] = None
    bedrooms: int
    bathrooms: int
    property_type: str
    furnished: bool = False
    size_sqft: float
    age_years: int = 0
    amenities: List[str] = []
    image_urls: List[str] = []
    neighborhood_score: Optional[int] = 70
    seller_id: Optional[str] = None


# ── Finance ───────────────────────────────────────────────────────────────────

class LoanEligibilityRequest(BaseModel):
    salary: float           # monthly salary in INR
    existing_emi: float     # existing monthly EMI obligations
    credit_score: int       # typically 300–900
    down_payment: float     # amount the buyer is putting up front

class LoanEligibilityResponse(BaseModel):
    max_loan_amount: float
    estimated_emi: float
    monthly_salary: float
    approval_chance: str    # "High" | "Medium" | "Low"
    explanation: str        # plain-English explanation of the calculation

class AffordabilityRequest(BaseModel):
    salary: float
    savings: float
    monthly_expenses: float
    proposed_emi: float

class AffordabilityResponse(BaseModel):
    verdict: str            # "Safe" | "Risky" | "Not Recommended"
    emi_to_income_ratio: float
    disposable_income: float
    explanation: str

class RentalOffsetRequest(BaseModel):
    emi: float
    expected_rent: float

class RentalOffsetResponse(BaseModel):
    effective_emi_burden: float
    monthly_savings: float
    explanation: str


# ── Recommendations ───────────────────────────────────────────────────────────

class UserPreferenceRequest(BaseModel):
    budget_max: float
    location: str
    bedrooms: int
    property_type: Optional[str] = None
    size_sqft: Optional[float] = 1000.0


# ── Chatbot ───────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str
    user_id: Optional[str] = None
    property_id: Optional[str] = None   # set when chatting from a property detail page
    history: Optional[List[dict]] = []  # [{role: "user"|"assistant", content: "..."}]

class ChatResponse(BaseModel):
    reply: str
    intent: Optional[str] = None        # detected intent label, useful for frontend
    confidence: Optional[float] = None  # similarity score 0–1
    matched_keyword: Optional[str] = None  # kept for backward compat


# ── Price Prediction ──────────────────────────────────────────────────────────

class PricePredictionResponse(BaseModel):
    predicted_price: float
    low_estimate: float
    high_estimate: float
    explanation: str


# ── Paginated Properties ──────────────────────────────────────────────────────

class PaginatedProperties(BaseModel):
    results: List[PropertyResponse]
    total_count: int
    page: int
    limit: int
    total_pages: int
