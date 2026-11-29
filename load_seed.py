
import bcrypt

from db import Base, engine, SessionLocal
from models import User, Route, Trip, Booking, Ledger
from seed_data import build


def load():
    # Drop all existing tables and recreate them
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    # Generate the seed data
    data = build()

    db = SessionLocal()

    try:
        # Hash the demo password
        password_hash = bcrypt.hashpw(
            data["demo_password"].encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

        # Insert users
        users = [
            User(
                id=item["id"],
                email=item["email"],
                password_hash=password_hash,
                full_name=item["full_name"],
                role=item["role"]
            )
            for item in data["users"]
        ]
        db.add_all(users)
        db.flush()

        # Insert routes
        routes = [
            Route(**item)
            for item in data["routes"]
        ]
        db.add_all(routes)
        db.flush()

        # Insert trips
        trips = [
            Trip(**item)
            for item in data["trips"]
        ]
        db.add_all(trips)
        db.flush()

        # Insert bookings
        bookings = [
            Booking(**item)
            for item in data["bookings"]
        ]
        db.add_all(bookings)
        db.flush()

        # Insert ledger entries
        ledger_entries = [
            Ledger(**item)
            for item in data["ledger"]
        ]
        db.add_all(ledger_entries)

        db.commit()

        print(
            "loaded: "
            + f"users={len(users)} "
            + f"routes={len(routes)} "
            + f"trips={len(trips)} "
            + f"bookings={len(bookings)} "
            + f"ledger={len(ledger_entries)}"
        )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    load()
