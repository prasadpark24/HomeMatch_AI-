"""
ml/entity_extractor.py — Extract structured entities from raw chat text.

Approach: regex + vocabulary lists. No ML model needed.
Interview explanation:
  "Entity extraction pulls specific values out of free-form text using patterns.
  For example, '2bhk apartment in Lawspet under 50 lakhs' extracts:
  bedrooms=2, property_type='Apartment', area='Lawspet', budget_max=5000000.
  These entities then drive a real MongoDB query instead of a keyword lookup."
"""

import re
from typing import Optional

# ── Puducherry locality vocabulary ────────────────────────────────────────────
# Same list used in generate_dataset.py — must stay in sync.
KNOWN_AREAS = [
    "white town", "heritage town", "lawspet", "reddiarpalayam", "muthialpet",
    "mudaliarpet", "ariyankuppam", "villianur", "kalapet", "thattanchavady",
    "saram", "nellithope", "bahour", "kirumampakkam", "pillaichavady",
    "indira nagar", "anna nagar", "rainbow nagar", "vaithikuppam", "solai nagar",
    "gorimedu", "koodapakkam", "sedarapet", "korkadu", "kurumbapet",
    "ouppalam", "mettupalayam", "ecr road", "auroville road",
    "pondicherry university", "puducherry", "pondicherry",
]

PROPERTY_TYPE_MAP = {
    "apartment": "Apartment",
    "flat": "Apartment",
    "independent house": "Independent House",
    "independent": "Independent House",
    "villa": "Villa",
    "villas": "Villa",
    "plot": "Plot",
    "land": "Plot",
    "house": "Independent House",
}


def _parse_money(text: str) -> Optional[float]:
    """
    Convert money expressions to raw INR floats.
    Handles: "50 lakhs", "50L", "1.2 crore", "1.2Cr", "5000000"
    Returns None if nothing found.
    """
    text = text.lower()

    # Crore patterns: "1.5 crore", "1.5cr", "1crore"
    m = re.search(r'(\d+(?:\.\d+)?)\s*(?:crore|cr)\b', text)
    if m:
        return float(m.group(1)) * 10_000_000

    # Lakh patterns: "50 lakhs", "50L", "50lakh"
    m = re.search(r'(\d+(?:\.\d+)?)\s*(?:lakh|lakhs|l)\b', text)
    if m:
        return float(m.group(1)) * 100_000

    # Plain large number ≥ 100000 (assume already INR)
    m = re.search(r'\b(\d{6,})\b', text)
    if m:
        return float(m.group(1))

    return None


def _parse_bedrooms(text: str) -> Optional[int]:
    """
    Extract bedroom count from expressions like:
    "2bhk", "2 bhk", "2 bedroom", "3-bedroom", "4 bed"
    """
    text = text.lower()
    m = re.search(r'(\d)\s*(?:bhk|bedroom|bed\b|-bed)', text)
    if m:
        return int(m.group(1))
    return None


def _parse_area(text: str) -> Optional[str]:
    """
    Check if any known Puducherry locality appears in the text.
    Returns the canonical area name (title-cased) if found.
    """
    lower = text.lower()
    # Sort by length descending so "pondicherry university" matches before "pondicherry"
    for area in sorted(KNOWN_AREAS, key=len, reverse=True):
        if area in lower:
            # Return the proper display form
            return area.title()
    return None


def _parse_property_type(text: str) -> Optional[str]:
    """Match property type keywords."""
    lower = text.lower()
    for keyword, canonical in PROPERTY_TYPE_MAP.items():
        if keyword in lower:
            return canonical
    return None


def _parse_salary(text: str) -> Optional[float]:
    """
    Extract salary/income from phrases like:
    "salary is 80000", "earn 80k", "income of 1 lakh", "my salary 70000"
    """
    lower = text.lower()
    # First try to find a number near salary/income keywords
    m = re.search(
        r'(?:salary|earn|income|ctc|pay)[^\d]{0,15}(\d+(?:\.\d+)?)\s*(?:lakh|lakhs|l|k)?\b',
        lower
    )
    if m:
        val = float(m.group(1))
        # Detect unit suffix in the broader context
        suffix_ctx = lower[m.start():m.end() + 5]
        if 'lakh' in suffix_ctx or ' l' in suffix_ctx:
            val *= 100_000
        elif 'k' in suffix_ctx and val < 1000:
            val *= 1000
        return val

    # Also handle "if my salary is 70000" pattern
    m = re.search(r'salary\s+(?:is\s+|of\s+)?(\d{4,})', lower)
    if m:
        return float(m.group(1))

    return None


def extract_entities(text: str) -> dict:
    """
    Main entry point. Returns a dict with all extractable entities.
    Any entity that wasn't found is None — callers skip None values.

    Example:
      "show me 2bhk villas in Lawspet under 60 lakhs"
      → {bedrooms: 2, property_type: 'Villa', area: 'Lawspet',
         budget_max: 6000000, salary: None}
    """
    return {
        "bedrooms":      _parse_bedrooms(text),
        "budget_max":    _parse_money(text),
        "area":          _parse_area(text),
        "property_type": _parse_property_type(text),
        "salary":        _parse_salary(text),
    }
