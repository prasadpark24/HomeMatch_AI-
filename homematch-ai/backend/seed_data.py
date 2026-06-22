"""
seed_data.py — Insert sample properties and users into MongoDB.
Run this once to make the app immediately demoable:
    python seed_data.py

This script is idempotent — it clears existing data before inserting fresh records.
"""
from db import properties_col, users_col
from auth_utils import hash_password

SAMPLE_PROPERTIES = [
    {
        "title": "Luxurious 3BHK Sea-View Apartment",
        "price": 15_000_000,
        "location": "Mumbai",
        "bedrooms": 3,
        "bathrooms": 2,
        "property_type": "apartment",
        "furnished": True,
        "size_sqft": 1450,
        "age_years": 2,
        "amenities": ["gym", "swimming pool", "parking", "security"],
        "image_urls": [
            "https://images.unsplash.com/photo-1545324418-cc1a3fa10c00?w=800",
            "https://images.unsplash.com/photo-1512917774080-9991f1c4c750?w=800",
        ],
        "neighborhood_score": 88,
        "seller_id": None,
    },
    {
        "title": "Cozy 2BHK Near IT Hub",
        "price": 7_500_000,
        "location": "Bangalore",
        "bedrooms": 2,
        "bathrooms": 2,
        "property_type": "apartment",
        "furnished": False,
        "size_sqft": 1100,
        "age_years": 5,
        "amenities": ["parking", "security", "power backup"],
        "image_urls": [
            "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?w=800",
        ],
        "neighborhood_score": 82,
        "seller_id": None,
    },
    {
        "title": "Spacious 4BHK Independent Villa",
        "price": 25_000_000,
        "location": "Hyderabad",
        "bedrooms": 4,
        "bathrooms": 3,
        "property_type": "villa",
        "furnished": True,
        "size_sqft": 3200,
        "age_years": 1,
        "amenities": ["garden", "parking", "security", "gym", "clubhouse"],
        "image_urls": [
            "https://images.unsplash.com/photo-1564013799919-ab600027ffc6?w=800",
        ],
        "neighborhood_score": 91,
        "seller_id": None,
    },
    {
        "title": "Budget 1BHK Starter Home",
        "price": 3_200_000,
        "location": "Pune",
        "bedrooms": 1,
        "bathrooms": 1,
        "property_type": "apartment",
        "furnished": False,
        "size_sqft": 580,
        "age_years": 8,
        "amenities": ["parking", "security"],
        "image_urls": [
            "https://images.unsplash.com/photo-1502672260266-1c1ef2d93688?w=800",
        ],
        "neighborhood_score": 65,
        "seller_id": None,
    },
    {
        "title": "Modern 3BHK in Prime Location",
        "price": 12_000_000,
        "location": "Delhi",
        "bedrooms": 3,
        "bathrooms": 2,
        "property_type": "apartment",
        "furnished": True,
        "size_sqft": 1600,
        "age_years": 3,
        "amenities": ["gym", "parking", "power backup", "intercom"],
        "image_urls": [
            "https://images.unsplash.com/photo-1484154218962-a197022b5858?w=800",
        ],
        "neighborhood_score": 85,
        "seller_id": None,
    },
    {
        "title": "Affordable 2BHK Family Apartment",
        "price": 5_500_000,
        "location": "Chennai",
        "bedrooms": 2,
        "bathrooms": 2,
        "property_type": "apartment",
        "furnished": False,
        "size_sqft": 950,
        "age_years": 6,
        "amenities": ["parking", "security", "children's play area"],
        "image_urls": [
            "https://images.unsplash.com/photo-1493809842364-78817add7ffb?w=800",
        ],
        "neighborhood_score": 72,
        "seller_id": None,
    },
    {
        "title": "Elegant 5BHK Bungalow with Pool",
        "price": 45_000_000,
        "location": "Mumbai",
        "bedrooms": 5,
        "bathrooms": 4,
        "property_type": "house",
        "furnished": True,
        "size_sqft": 5000,
        "age_years": 0,
        "amenities": ["swimming pool", "garden", "home theatre", "gym", "parking"],
        "image_urls": [
            "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?w=800",
        ],
        "neighborhood_score": 95,
        "seller_id": None,
    },
    {
        "title": "Newly Constructed 2BHK Flat",
        "price": 6_800_000,
        "location": "Ahmedabad",
        "bedrooms": 2,
        "bathrooms": 2,
        "property_type": "apartment",
        "furnished": False,
        "size_sqft": 1050,
        "age_years": 0,
        "amenities": ["parking", "security", "rooftop garden"],
        "image_urls": [
            "https://images.unsplash.com/photo-1560184897-ae75f418493e?w=800",
        ],
        "neighborhood_score": 74,
        "seller_id": None,
    },
    {
        "title": "Charming Row House",
        "price": 8_900_000,
        "location": "Pune",
        "bedrooms": 3,
        "bathrooms": 2,
        "property_type": "house",
        "furnished": False,
        "size_sqft": 1800,
        "age_years": 10,
        "amenities": ["garden", "parking"],
        "image_urls": [
            "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=800",
        ],
        "neighborhood_score": 78,
        "seller_id": None,
    },
    {
        "title": "Investment Plot in Growing Area",
        "price": 4_000_000,
        "location": "Jaipur",
        "bedrooms": 0,
        "bathrooms": 0,
        "property_type": "plot",
        "furnished": False,
        "size_sqft": 2400,
        "age_years": 0,
        "amenities": ["gated community", "roads", "electricity connection"],
        "image_urls": [
            "https://images.unsplash.com/photo-1500382017468-9049fed747ef?w=800",
        ],
        "neighborhood_score": 61,
        "seller_id": None,
    },
    {
        "title": "Semi-Furnished 3BHK Close to Metro",
        "price": 9_500_000,
        "location": "Delhi",
        "bedrooms": 3,
        "bathrooms": 2,
        "property_type": "apartment",
        "furnished": True,
        "size_sqft": 1350,
        "age_years": 4,
        "amenities": ["gym", "parking", "security", "jogging track"],
        "image_urls": [
            "https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?w=800",
        ],
        "neighborhood_score": 83,
        "seller_id": None,
    },
    {
        "title": "Riverside 2BHK with Balcony",
        "price": 6_200_000,
        "location": "Kolkata",
        "bedrooms": 2,
        "bathrooms": 1,
        "property_type": "apartment",
        "furnished": False,
        "size_sqft": 900,
        "age_years": 7,
        "amenities": ["parking", "security"],
        "image_urls": [
            "https://images.unsplash.com/photo-1487958449943-2429e8be8625?w=800",
        ],
        "neighborhood_score": 69,
        "seller_id": None,
    },
    {
        "title": "Premium Studio Apartment",
        "price": 4_500_000,
        "location": "Bangalore",
        "bedrooms": 1,
        "bathrooms": 1,
        "property_type": "apartment",
        "furnished": True,
        "size_sqft": 650,
        "age_years": 1,
        "amenities": ["gym", "co-working space", "rooftop", "security"],
        "image_urls": [
            "https://images.unsplash.com/photo-1536376072261-38c75010e6c9?w=800",
        ],
        "neighborhood_score": 80,
        "seller_id": None,
    },
    {
        "title": "Gated Community Villa",
        "price": 18_000_000,
        "location": "Hyderabad",
        "bedrooms": 3,
        "bathrooms": 3,
        "property_type": "villa",
        "furnished": False,
        "size_sqft": 2400,
        "age_years": 2,
        "amenities": ["clubhouse", "gym", "swimming pool", "garden", "security"],
        "image_urls": [
            "https://images.unsplash.com/photo-1600047509807-ba8f99d2cdde?w=800",
        ],
        "neighborhood_score": 89,
        "seller_id": None,
    },
    {
        "title": "Old but Spacious 4BHK Heritage Home",
        "price": 11_000_000,
        "location": "Kolkata",
        "bedrooms": 4,
        "bathrooms": 3,
        "property_type": "house",
        "furnished": False,
        "size_sqft": 2800,
        "age_years": 20,
        "amenities": ["garden", "parking"],
        "image_urls": [
            "https://images.unsplash.com/photo-1568605114967-8130f3a36994?w=800",
        ],
        "neighborhood_score": 62,
        "seller_id": None,
    },
]

SAMPLE_USERS = [
    {
        "name": "Rahul Sharma",
        "email": "rahul@example.com",
        "password_hash": hash_password("password123"),
        "role": "buyer",
        "salary": 80000,
        "savings": 1_500_000,
        "existing_loan_emi": 5000,
        "credit_score": 760,
    },
    {
        "name": "Priya Singh",
        "email": "priya@example.com",
        "password_hash": hash_password("password123"),
        "role": "seller",
        "salary": 120000,
        "savings": 3_000_000,
        "existing_loan_emi": 0,
        "credit_score": 810,
    },
]


def seed():
    print("Clearing existing data...")
    properties_col.delete_many({})
    users_col.delete_many({})

    print(f"Inserting {len(SAMPLE_PROPERTIES)} properties...")
    result = properties_col.insert_many(SAMPLE_PROPERTIES)
    print(f"  Inserted property IDs: {[str(i) for i in result.inserted_ids[:3]]}...")

    print(f"Inserting {len(SAMPLE_USERS)} users...")
    result = users_col.insert_many(SAMPLE_USERS)
    print(f"  Inserted user IDs: {[str(i) for i in result.inserted_ids]}")

    print("\nSeed complete! Test credentials:")
    print("  Buyer:  rahul@example.com / password123")
    print("  Seller: priya@example.com / password123")


if __name__ == "__main__":
    seed()
