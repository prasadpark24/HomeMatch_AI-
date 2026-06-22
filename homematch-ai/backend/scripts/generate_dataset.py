"""
scripts/generate_dataset.py — Generate 25,000 Puducherry property listings.

Run from the backend/ directory:
    python -m scripts.generate_dataset

Strategy:
- Prices are correlated with bedrooms + size using simple if/else bands
  (realistic enough for demo; not a simulation)
- 30 real Puducherry localities, evenly distributed
- Bulk insert in batches of 1000 — much faster than 25,000 individual inserts
- Drops the existing properties collection first to avoid stale/mixed data
"""

import sys
import os
import random
from datetime import datetime

# Add the backend root to sys.path so we can import db
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db import properties_col, users_col
from faker import Faker

fake = Faker("en_IN")
random.seed(42)

# ── Configuration ──────────────────────────────────────────────────────────────

TOTAL_ROWS    = 25_000
BATCH_SIZE    = 1_000
CITY          = "Puducherry"

LOCALITIES = [
    "White Town", "Heritage Town", "Lawspet", "Reddiarpalayam", "Muthialpet",
    "Mudaliarpet", "Ariyankuppam", "Villianur", "Kalapet", "Thattanchavady",
    "Saram", "Nellithope", "Bahour", "Kirumampakkam", "Pillaichavady",
    "Indira Nagar", "Anna Nagar", "Rainbow Nagar", "Vaithikuppam", "Solai Nagar",
    "Gorimedu", "Koodapakkam", "Sedarapet", "Korkadu", "Kurumbapet",
    "Ouppalam", "Mettupalayam", "ECR Road area", "Auroville Road",
    "Pondicherry University area",
]

PROPERTY_TYPES = ["Apartment", "Independent House", "Villa", "Plot"]

ALL_AMENITIES = [
    "Parking", "Lift", "Power Backup", "Garden", "Security",
    "Gym", "Swimming Pool", "Children's Play Area",
]

# Placeholder image pool (Unsplash property images)
IMAGE_POOL = [
    "https://placehold.co/600x400/e2e8f0/475569?text=Property",
    "https://images.unsplash.com/photo-1560518883-ce09059eeffa?w=600",
    "https://images.unsplash.com/photo-1545324418-cc1a3fa10c00?w=600",
    "https://images.unsplash.com/photo-1512917774080-9991f1c4c750?w=600",
    "https://images.unsplash.com/photo-1564013799919-ab600027ffc6?w=600",
    "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?w=600",
]

# Premium localities command higher prices
PREMIUM_AREAS = {"White Town", "Heritage Town", "ECR Road area", "Auroville Road", "Kalapet"}
MID_AREAS     = {"Lawspet", "Reddiarpalayam", "Anna Nagar", "Indira Nagar", "Rainbow Nagar",
                 "Gorimedu", "Pondicherry University area"}


# ── Price + Size Correlation ───────────────────────────────────────────────────

def _size_for_bedrooms(bedrooms: int, property_type: str) -> int:
    """
    Size bands loosely correlated with bedroom count.
    Plots are measured differently (land area).
    """
    if property_type == "Plot":
        return random.randint(800, 3000)   # sqft of land

    base = {1: (400, 750), 2: (700, 1200), 3: (1100, 1900), 4: (1600, 2800), 5: (2200, 4500)}
    lo, hi = base.get(bedrooms, (600, 1200))
    return random.randint(lo, hi)


def _price_for_property(bedrooms: int, size_sqft: int, area: str, property_type: str) -> int:
    """
    Price bands in INR — realistic for Puducherry (2024 market):
    - White Town / Heritage Town: ₹8,000–18,000/sqft (premium)
    - ECR / Auroville Road: ₹5,000–10,000/sqft (popular with expats)
    - Mid areas (Lawspet etc.): ₹3,500–6,500/sqft
    - Outskirts (Villianur, Bahour, etc.): ₹2,000–4,500/sqft

    Plot prices are per sqft of land, different band.
    """
    if property_type == "Plot":
        # Land price: ₹2,000–12,000/sqft depending on area
        if area in PREMIUM_AREAS:
            rate = random.randint(6000, 12000)
        elif area in MID_AREAS:
            rate = random.randint(3000, 6500)
        else:
            rate = random.randint(1500, 3500)
        return size_sqft * rate

    # Built-up price per sqft
    if area in PREMIUM_AREAS:
        rate = random.randint(7000, 18000)
    elif area in MID_AREAS:
        rate = random.randint(3500, 7000)
    else:
        rate = random.randint(2000, 4500)

    base_price = size_sqft * rate

    # Age discount: old properties cost less
    # (age is applied later via age_years field; keep base price as-is here)

    # Small bedroom premium on top of sqft price
    bedroom_premium = bedrooms * random.randint(50_000, 150_000)

    price = base_price + bedroom_premium

    # Clamp to ₹15L – ₹2Cr range as specified
    return max(1_500_000, min(price, 20_000_000))


def _bathrooms_for_bedrooms(bedrooms: int) -> int:
    """Bathrooms loosely proportional to bedrooms."""
    if bedrooms == 1:
        return 1
    elif bedrooms == 2:
        return random.choice([1, 2])
    elif bedrooms == 3:
        return random.choice([2, 2, 3])
    elif bedrooms == 4:
        return random.choice([2, 3, 3])
    else:
        return random.choice([3, 4])


def _neighborhood_score(area: str) -> int:
    """Stub neighborhood score 1–100 per locality."""
    scores = {
        "White Town": 95, "Heritage Town": 92, "ECR Road area": 88,
        "Auroville Road": 85, "Kalapet": 83, "Pondicherry University area": 80,
        "Lawspet": 78, "Reddiarpalayam": 76, "Anna Nagar": 74,
        "Indira Nagar": 73, "Rainbow Nagar": 72, "Gorimedu": 71,
        "Mudaliarpet": 70, "Muthialpet": 69, "Thattanchavady": 68,
        "Ariyankuppam": 67, "Ouppalam": 66, "Mettupalayam": 65,
        "Nellithope": 64, "Saram": 63, "Vaithikuppam": 62,
        "Solai Nagar": 61, "Koodapakkam": 60, "Pillaichavady": 59,
        "Sedarapet": 58, "Kirumampakkam": 57, "Korkadu": 56,
        "Kurumbapet": 55, "Bahour": 54, "Villianur": 52,
    }
    return scores.get(area, 65)


# ── Generator ─────────────────────────────────────────────────────────────────

def generate_row(area: str, seller_id: str) -> dict:
    """Generate one property document."""
    property_type = random.choice(PROPERTY_TYPES)

    # Plots have no bedrooms/bathrooms
    if property_type == "Plot":
        bedrooms  = 0
        bathrooms = 0
    else:
        bedrooms  = random.choices([1, 2, 3, 4, 5], weights=[15, 35, 30, 15, 5])[0]
        bathrooms = _bathrooms_for_bedrooms(bedrooms)

    size_sqft  = _size_for_bedrooms(bedrooms, property_type)
    age_years  = random.randint(0, 30)
    price      = _price_for_property(bedrooms, size_sqft, area, property_type)

    # Age discount: each year beyond 5 reduces price by 0.5%
    if age_years > 5:
        price = int(price * (1 - 0.005 * (age_years - 5)))
    price = max(1_500_000, price)  # floor at ₹15L

    furnished  = random.choice([True, False, False])  # 33% furnished
    n_amenities = 0 if property_type == "Plot" else random.randint(1, 5)
    amenities  = random.sample(ALL_AMENITIES, n_amenities)

    title_bhk = f"{bedrooms}BHK " if bedrooms > 0 else ""
    title     = f"{title_bhk}{property_type} in {area}"

    return {
        "title":              title,
        "price":              price,
        "city":               CITY,
        "area":               area,
        "location":           CITY,   # kept for backward-compat with old queries
        "bedrooms":           bedrooms,
        "bathrooms":          bathrooms,
        "property_type":      property_type,
        "furnished":          furnished,
        "size_sqft":          float(size_sqft),
        "age_years":          age_years,
        "amenities":          amenities,
        "image_urls":         [random.choice(IMAGE_POOL)],
        "neighborhood_score": _neighborhood_score(area),
        "seller_id":          seller_id,
    }


# ── Main ───────────────────────────────────────────────────────────────────────

def run():
    print(f"Generating {TOTAL_ROWS:,} Puducherry property listings...")

    # Get a seller_id from existing users (or use a fixed dummy)
    seller = users_col.find_one({"role": "seller"})
    seller_id = str(seller["_id"]) if seller else "000000000000000000000000"

    # Clear existing properties collection
    deleted = properties_col.delete_many({})
    print(f"Cleared {deleted.deleted_count:,} existing documents from properties collection.")

    # Generate rows evenly across all localities
    rows = []
    per_locality = TOTAL_ROWS // len(LOCALITIES)
    remainder    = TOTAL_ROWS % len(LOCALITIES)

    for i, area in enumerate(LOCALITIES):
        count = per_locality + (1 if i < remainder else 0)
        for _ in range(count):
            rows.append(generate_row(area, seller_id))

    random.shuffle(rows)   # shuffle so pagination isn't locality-sorted

    # Bulk insert in batches of BATCH_SIZE
    total_inserted = 0
    for i in range(0, len(rows), BATCH_SIZE):
        batch = rows[i : i + BATCH_SIZE]
        properties_col.insert_many(batch, ordered=False)
        total_inserted += len(batch)
        if total_inserted % 5000 == 0 or total_inserted == len(rows):
            print(f"  Inserted {total_inserted:,} / {len(rows):,}...")

    print(f"\n✅ Done! Total inserted: {total_inserted:,}")

    # ── Summary stats ──────────────────────────────────────────────────────────
    print("\n── Summary ────────────────────────────────────────────────────────")
    prices  = [r["price"] for r in rows]
    print(f"  Min price:  ₹{min(prices):,.0f}")
    print(f"  Max price:  ₹{max(prices):,.0f}")
    print(f"  Avg price:  ₹{sum(prices)/len(prices):,.0f}")

    print("\n── Count per area ─────────────────────────────────────────────────")
    from collections import Counter
    area_counts = Counter(r["area"] for r in rows)
    for area, cnt in sorted(area_counts.items(), key=lambda x: -x[1]):
        print(f"  {area:<35s}: {cnt:,}")


if __name__ == "__main__":
    run()
