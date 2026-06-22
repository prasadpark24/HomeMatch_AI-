"""
routers/properties.py — CRUD for property listings + price prediction.

Key fixes (v2):
- Location search now checks BOTH `location` (legacy) AND `area`/`city` (new dataset)
- Pondicherry ↔ Puducherry synonym normalization
- Every filter is strictly optional — only added to query if provided & non-empty
- Pagination: page + limit params, returns total_count
- Debug query logging (guarded by DEBUG env var)
"""
import os
import logging
from fastapi import APIRouter, HTTPException, Query, Header
from typing import Optional, List
from bson import ObjectId
from db import properties_col
from models import PropertyCreate, PropertyResponse, PricePredictionResponse, PaginatedProperties
from auth_utils import decode_token
import math

router = APIRouter(prefix="/properties", tags=["Properties"])
logger = logging.getLogger(__name__)
DEBUG = os.getenv("DEBUG", "true").lower() == "true"

# ── Synonym map: any of these inputs → the regex pattern to search ────────────
# Both spellings must resolve to the same results.
LOCATION_SYNONYMS = {
    "pondicherry": "puducherry|pondicherry",
    "puducherry":  "puducherry|pondicherry",
}


def _normalize_location(loc: str) -> str:
    """
    Normalize location synonyms so both spellings hit the same documents.
    e.g. "Pondicherry" → regex "puducherry|pondicherry" (case-insensitive)
    Falls back to the raw input if no synonym mapping exists.
    """
    return LOCATION_SYNONYMS.get(loc.lower().strip(), loc)


def _serialize(doc: dict) -> dict:
    """Convert MongoDB ObjectId to string; ensure all required fields exist."""
    doc["id"] = str(doc.pop("_id"))
    doc["seller_id"] = str(doc.get("seller_id", "")) or None
    # Guarantee backward-compat fields for old seed data
    doc.setdefault("location", doc.get("city") or doc.get("area") or "")
    doc.setdefault("city", None)
    doc.setdefault("area", None)
    doc.setdefault("neighborhood_score", 70)
    return doc


def _build_location_query(location: str) -> dict:
    """
    Build an $or clause that searches across all three location fields:
      - `location`  (legacy field used by original seed data)
      - `city`      (new dataset: always "Puducherry")
      - `area`      (new dataset: specific locality, e.g. "White Town")

    Uses case-insensitive regex so partial matches work:
      "Pondicherry" → matches docs where city="Puducherry" via synonym regex
      "White Town"  → matches docs where area="White Town"
      "Mumbai"      → matches docs where location="Mumbai"
    """
    pattern = _normalize_location(location)
    regex_filter = {"$regex": pattern, "$options": "i"}
    return {
        "$or": [
            {"location": regex_filter},
            {"city":     regex_filter},
            {"area":     regex_filter},
        ]
    }


@router.post("", response_model=PropertyResponse)
def create_property(body: PropertyCreate,
                    authorization: Optional[str] = Header(None)):
    """Seller creates a new listing. Requires Bearer JWT."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")

    payload = decode_token(authorization.split(" ")[1])
    seller_id = payload.get("sub")

    doc = body.model_dump()
    doc["seller_id"] = seller_id

    result = properties_col.insert_one(doc)
    doc["id"] = str(result.inserted_id)
    doc.pop("_id", None)
    return doc


@router.get("", response_model=PaginatedProperties)
def list_properties(
    budget_max:    Optional[float] = Query(None, description="Max price in INR"),
    location:      Optional[str]   = Query(None, description="City, area, or neighborhood"),
    bedrooms:      Optional[int]   = Query(None, description="Exact bedroom count"),
    property_type: Optional[str]   = Query(None, description="apartment | house | villa | plot"),
    page:          int             = Query(1,  ge=1,   description="Page number (1-indexed)"),
    limit:         int             = Query(20, ge=1, le=100, description="Results per page"),
):
    """
    List properties with optional filters + pagination.

    Rules:
    - Every filter is optional — only applied when the param is provided and non-empty.
    - location searches `location`, `city`, AND `area` fields via case-insensitive regex.
    - Pondicherry and Puducherry are treated as synonyms automatically.
    - Returns { results, total_count, page, limit, total_pages }.
    """
    query: dict = {}

    # ── Budget filter ──────────────────────────────────────────────────────────
    # Only add if budget_max was explicitly provided and is > 0
    if budget_max is not None and budget_max > 0:
        query["price"] = {"$lte": budget_max}

    # ── Location filter ────────────────────────────────────────────────────────
    # Strip whitespace; skip if empty string was passed
    if location and location.strip():
        loc_clause = _build_location_query(location.strip())
        query.update(loc_clause)   # merges $or into the top-level query

    # ── Bedrooms filter ────────────────────────────────────────────────────────
    if bedrooms is not None:
        query["bedrooms"] = bedrooms

    # ── Property type filter ───────────────────────────────────────────────────
    # Case-insensitive regex so "Apartment" matches "apartment"
    if property_type and property_type.strip():
        query["property_type"] = {"$regex": f"^{property_type.strip()}$", "$options": "i"}

    # ── Debug log ──────────────────────────────────────────────────────────────
    if DEBUG:
        logger.info(f"[properties] MongoDB query: {query}")
        print(f"[DEBUG] /properties query: {query}")   # visible in uvicorn console

    # ── Execute with pagination ────────────────────────────────────────────────
    skip = (page - 1) * limit
    total_count = properties_col.count_documents(query)
    docs = list(properties_col.find(query).skip(skip).limit(limit))

    if DEBUG:
        print(f"[DEBUG] total_count={total_count}, returning {len(docs)} docs (page={page})")

    total_pages = max(1, math.ceil(total_count / limit))
    serialized = [_serialize(d) for d in docs]

    return PaginatedProperties(
        results=serialized,
        total_count=total_count,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )


@router.get("/{property_id}", response_model=PropertyResponse)
def get_property(property_id: str):
    """Fetch a single property by MongoDB ObjectId."""
    try:
        oid = ObjectId(property_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid property ID")

    doc = properties_col.find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=404, detail="Property not found")
    return _serialize(doc)


@router.get("/{property_id}/predicted-price",
            response_model=PricePredictionResponse)
def predicted_price(property_id: str):
    """Predict fair market price using the trained Linear Regression model."""
    try:
        oid = ObjectId(property_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid property ID")

    doc = properties_col.find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=404, detail="Property not found")

    from ml.price_predictor import predict_price

    # Prefer area over location for the display label
    location_label = doc.get("area") or doc.get("city") or doc.get("location", "Unknown")

    features = {
        "size_sqft": doc.get("size_sqft", 1000),
        "bedrooms":  doc.get("bedrooms", 2),
        "bathrooms": doc.get("bathrooms", 1),
        "age_years": doc.get("age_years", 0),
        "location":  location_label,
    }

    return predict_price(features)
