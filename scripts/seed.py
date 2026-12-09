"""Admin user + CSV theke flats database e dhukay. Chalate: uv run python -m scripts.seed
(age: uv run alembic upgrade head)"""
import asyncio
import csv
from pathlib import Path

from app.core.config import settings
from app.core.database import SessionLocal
from app.modules.auth.models import ROLE_ADMIN
from app.modules.auth.repository import UserRepository
from app.modules.flats.models import Flat
from app.modules.flats.repository import FlatRepository
from app.core.security import hash_password

CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "dhaka_flats_dataset.csv"


async def run() -> None:
    async with SessionLocal() as session:
        users = UserRepository(session)
        if settings.admin_email and settings.admin_password:
            if not await users.get_by_email(settings.admin_email.lower()):
                await users.create(email=settings.admin_email.lower(), role=ROLE_ADMIN, full_name="Admin",
                                   hashed_password=hash_password(settings.admin_password))
                print(f"Admin created: {settings.admin_email}")
        else:
            print("ADMIN_EMAIL / ADMIN_PASSWORD set kora nai, admin user banano holo na.")

        flats = FlatRepository(session)
        if await flats.count() > 0:
            print("Flats already exist, skipping CSV import.")
            return
        with open(CSV_PATH, newline="", encoding="utf-8") as f:
            rows = [Flat(
                project_name=r["project_name"], builder_name=r["builder_name"], location=r["location"],
                latitude=float(r["latitude"]), longitude=float(r["longitude"]), status=r["status"],
                handover_year=int(r["handover_year"]), size_sqft=int(r["size_sqft"]),
                bedrooms=int(r["bedrooms"]), bathrooms=int(r["bathrooms"]), balconies=int(r["balconies"]),
                floor=int(r["floor"]), facing=r["facing"], lift=r["lift"] == "Yes",
                parking=r["parking"] == "Yes", price_bdt=int(r["price_bdt"])) for r in csv.DictReader(f)]
        await flats.add_many(rows)
        print(f"Imported {len(rows)} flats.")


if __name__ == "__main__":
    asyncio.run(run())
