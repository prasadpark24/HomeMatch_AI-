"""
routers/recommendations.py — Content-based property recommendations.
"""
from fastapi import APIRouter, Query, HTTPException
from typing import List, Optional
from db import properties_col, users_col
from models import PropertyResponse, UserPreferenceRequest
from bson import ObjectId

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


@router.get("", response_model=List[PropertyResponse])
def get_recommendations(
    user_id: Optional[str] = Query(None),
    budget_max: Optional[float] = Query(None),
    location: Optional[str] = Query(None),
    bedrooms: Optional[int] = Query(None),
    property_type: Optional[str] = Query(None),
    size_sqft: Optional[float] = Query(1000.0),
    top_n: int = Query(5, le=20),
):
    """
    Return top-N property recommendations using cosine similarity.

    If user_id is provided, we load their saved preferences from the DB.
    Otherwise we use the query params as the preference vector.

    Interview explanation:
    Content-based filtering = "find items similar to what this user likes."
    We encode each property as a numeric vector and use cosine similarity
    to measure how close each property is to the user's preference vector.
    No training needed — it's pure math, not a learned model.
    """
    # Build preference vector from user record if available
    if user_id:
        try:
            user = users_col.find_one({"_id": ObjectId(user_id)})
        except Exception:
            user = None

        if user:
            # Fall back to query params if user fields are missing
            budget_max = budget_max or user.get("salary", 50000) * 60
            bedrooms = bedrooms or 2

    # Provide sensible defaults
    budget_max = budget_max or 10_000_000
    bedrooms = bedrooms or 2
    size_sqft = size_sqft or 1000.0

    prefs = UserPreferenceRequest(
        budget_max=budget_max,
        location=location or "",
        bedrooms=bedrooms,
        property_type=property_type,
        size_sqft=size_sqft,
    )

    # Fetch all properties (small dataset — fine for MVP)
    all_props = list(properties_col.find({}))
    if not all_props:
        return []

    from ml.recommender import get_recommendations as ml_recommend
    ranked = ml_recommend(all_props, prefs, top_n=top_n)

    # Serialize ObjectId fields
    for p in ranked:
        p["id"] = str(p.pop("_id"))
        if "seller_id" in p:
            p["seller_id"] = str(p["seller_id"]) if p["seller_id"] else None
        # Guarantee backward-compat fields
        p.setdefault("location", p.get("city") or p.get("area") or "")
        p.setdefault("city", None)
        p.setdefault("area", None)
        p.setdefault("neighborhood_score", 70)

    return ranked
