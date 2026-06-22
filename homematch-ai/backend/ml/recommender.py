"""
ml/recommender.py — Content-Based Filtering using Cosine Similarity.

Interview explanation (2-3 sentences):
"Content-based filtering recommends items similar to what the user prefers,
based on item features rather than other users' behavior. We represent each
property as a numeric vector and compute cosine similarity between the user's
preference vector and every property. The properties with the highest similarity
scores are returned as recommendations."

No training step needed — cosine similarity is a distance metric, not a learned model.
"""
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from typing import List, Dict, Any
from models import UserPreferenceRequest

# Map location names to numeric codes so they fit in a feature vector.
# In production this would be learned from data (label encoding or embeddings).
LOCATION_MAP = {
    "mumbai": 1, "delhi": 2, "bangalore": 3, "hyderabad": 4,
    "chennai": 5, "pune": 6, "kolkata": 7, "ahmedabad": 8,
    "jaipur": 9, "surat": 10,
}

PROPERTY_TYPE_MAP = {
    "apartment": 1, "house": 2, "villa": 3, "plot": 4,
}


def _encode_location(location: str) -> float:
    """Convert location string to a number. Unknown cities get code 5 (midpoint)."""
    return float(LOCATION_MAP.get(location.lower().strip(), 5))


def _encode_property_type(ptype: str) -> float:
    return float(PROPERTY_TYPE_MAP.get(str(ptype).lower().strip(), 1))


def _property_to_vector(prop: dict) -> np.ndarray:
    """
    Convert a property document into a 5-dimensional feature vector:
    [normalized_price, bedrooms, bathrooms, location_encoded, normalized_size]

    Normalization divides by a reasonable max so all features are in [0, 1].
    This prevents a large price from dominating the similarity calculation.
    """
    price_norm = prop.get("price", 0) / 100_000_000   # normalize by 10 crore
    size_norm = prop.get("size_sqft", 0) / 10_000      # normalize by 10k sqft
    loc_enc = _encode_location(prop.get("location", ""))
    loc_norm = loc_enc / 10.0                           # normalize by max code (10)
    ptype_norm = _encode_property_type(prop.get("property_type", "apartment")) / 4.0

    return np.array([
        price_norm,
        prop.get("bedrooms", 0) / 10.0,     # normalize by 10 bedrooms max
        prop.get("bathrooms", 0) / 5.0,     # normalize by 5 bathrooms max
        loc_norm,
        size_norm,
    ], dtype=float)


def _preference_to_vector(prefs: UserPreferenceRequest) -> np.ndarray:
    """Convert user preferences into the same 5-dimensional feature space."""
    price_norm = prefs.budget_max / 100_000_000
    size_norm = (prefs.size_sqft or 1000) / 10_000
    loc_norm = _encode_location(prefs.location) / 10.0
    ptype_norm = _encode_property_type(prefs.property_type or "apartment") / 4.0

    return np.array([
        price_norm,
        prefs.bedrooms / 10.0,
        1.0 / 5.0,          # assume 1 bathroom as default preference
        loc_norm,
        size_norm,
    ], dtype=float)


def get_recommendations(
    properties: List[Dict[str, Any]],
    prefs: UserPreferenceRequest,
    top_n: int = 5,
) -> List[Dict[str, Any]]:
    """
    Return the top_n most similar properties to the user's preference vector.

    Steps:
    1. Build a matrix where each row = one property's feature vector.
    2. Build the preference vector for the user.
    3. Compute cosine similarity between preference and every property.
    4. Sort by descending similarity score and return top_n.
    """
    if not properties:
        return []

    # Build property matrix: shape (n_properties, 5)
    prop_matrix = np.array([_property_to_vector(p) for p in properties])

    # Build preference vector: shape (1, 5)
    pref_vector = _preference_to_vector(prefs).reshape(1, -1)

    # Cosine similarity: shape (1, n_properties) → flatten to 1-D
    similarities = cosine_similarity(pref_vector, prop_matrix).flatten()

    # Get indices sorted by descending similarity
    ranked_indices = np.argsort(similarities)[::-1][:top_n]

    return [properties[i] for i in ranked_indices]
