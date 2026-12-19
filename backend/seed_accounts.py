from app import db
from werkzeug.security import generate_password_hash

test_accounts = [
    {
        "name": "Test Collection Point",
        "email": "collection@example.com",
        "password": os.getenv("TEST_COLLECTION_PASSWORD"),
        "role": "collection_point"
    },
    {
        "name": "Test Shelter",
        "email": "shelter@example.com",
        "password": os.getenv("TEST_SHELTER_PASSWORD"),
        "role": "shelter"
    }
]

for account in test_accounts:

    existing = db.users.find_one({
        "email": account["email"]
    })

    if existing:
        print(f"{account['email']} already exists")
        continue

    db.users.insert_one({
        "name": account["name"],
        "email": account["email"],
        "password_hash": generate_password_hash(account["password"]),
        "role": account["role"],
        "is_active": True
    })

    print(f"Created {account['email']}")
