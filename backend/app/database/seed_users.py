from getpass import getpass

from app.database.connection import (
    connect_database,
    close_database,
    get_users_collection
)
from app.auth.security import hash_password


DEMO_USERS = [
    {
        "name": "ImpactLens Admin",
        "email": "admin@impactlens.ai",
        "role": "admin"
    },
    {
        "name": "ImpactLens Analyst",
        "email": "analyst@impactlens.ai",
        "role": "analyst"
    },
    {
        "name": "ImpactLens Viewer",
        "email": "viewer@impactlens.ai",
        "role": "viewer"
    }
]


def seed_users():
    connect_database()

    users = get_users_collection()

    if users is None:
        raise RuntimeError(
            "Database connection failed. Check your MongoDB URI."
        )

    users.create_index("email", unique=True)

    try:
        for user in DEMO_USERS:
            print(f"\nCreating/updating: {user['email']}")

            password = getpass("Enter demo password (minimum 8 characters): ")

            if len(password) < 8:
                print("Password must contain at least 8 characters.")
                continue

            user["email"] = user["email"].lower()
            user["password"] = hash_password(password)
            user["is_active"] = True

            users.update_one(
                {"email": user["email"]},
                {"$set": user},
                upsert=True
            )

            print(f"{user['role'].upper()} account saved successfully.")

        print("\nDemo user setup completed.")

    finally:
        close_database()


if __name__ == "__main__":
    seed_users()