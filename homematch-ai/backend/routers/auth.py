"""
routers/auth.py — Signup and Login endpoints.
"""
from fastapi import APIRouter, HTTPException
from bson import ObjectId
from db import users_col
from models import SignupRequest, LoginRequest, TokenResponse
from auth_utils import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/signup", response_model=TokenResponse)
def signup(body: SignupRequest):
    """
    Register a new user.
    - Checks for duplicate email.
    - Hashes password before storing (never store plaintext).
    - Returns a JWT so the user is immediately logged in after signup.
    """
    if users_col.find_one({"email": body.email}):
        raise HTTPException(status_code=400, detail="Email already registered")

    user_doc = {
        "name": body.name,
        "email": body.email,
        "password_hash": hash_password(body.password),
        "role": body.role.value,
        "salary": body.salary,
        "savings": body.savings,
        "existing_loan_emi": body.existing_loan_emi,
        "credit_score": body.credit_score,
    }
    result = users_col.insert_one(user_doc)
    user_id = str(result.inserted_id)

    token = create_access_token({"sub": user_id, "role": body.role.value})
    return TokenResponse(access_token=token, user_id=user_id,
                         name=body.name, role=body.role.value)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest):
    """
    Authenticate an existing user.
    Returns a JWT on success, 401 on bad credentials.
    """
    user = users_col.find_one({"email": body.email})
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    user_id = str(user["_id"])
    token = create_access_token({"sub": user_id, "role": user["role"]})
    return TokenResponse(access_token=token, user_id=user_id,
                         name=user["name"], role=user["role"])
