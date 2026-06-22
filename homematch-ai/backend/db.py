"""
db.py — Single MongoDB connection config.
All routers import `db` from here so there's only one connection pool.

Indexes are created here on startup (create_index is idempotent — safe to
call every time the app starts; MongoDB skips creation if the index exists).
"""
import os
from pymongo import MongoClient, ASCENDING
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME   = os.getenv("DB_NAME", "homematch")

# One global client + database
client = MongoClient(MONGO_URI)
db     = client[DB_NAME]

# Collection handles
properties_col = db["properties"]
users_col      = db["users"]
inquiries_col  = db["inquiries"]

# ── Indexes (idempotent — safe to run every startup) ──────────────────────────
# These make filter queries on 25k+ documents fast.
# Without indexes, MongoDB does a full collection scan on every search.
properties_col.create_index("area")           # locality filter
properties_col.create_index("city")           # city filter
properties_col.create_index("location")       # legacy location field
properties_col.create_index("price")          # budget_max range query
properties_col.create_index("bedrooms")       # bedroom exact match
properties_col.create_index("property_type")  # type filter

# Compound index for the most common combined query
properties_col.create_index(
    [("city", ASCENDING), ("bedrooms", ASCENDING), ("price", ASCENDING)],
    name="city_bedrooms_price"
)
