import asyncio
import os
import tempfile

# Settings import howar AGE env set kora lagbe
_tmp = tempfile.mkdtemp()
os.environ.update(
    SECRET_KEY="test-secret-key-test-secret-key-1234",
    DATABASE_URL=os.environ.get("TEST_DATABASE_URL", f"sqlite+aiosqlite:///{_tmp}/test.db"),   # TEST_DATABASE_URL = PostgreSQL e test korte
    ADMIN_EMAIL="admin@test.com",
    ADMIN_PASSWORD="AdminPass123",
    LLM_PROVIDER="mock",
    EMBEDDING_PROVIDER="hash",
    MODEL_PATH=f"{_tmp}/price_model.joblib",
)

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def client():
    command.upgrade(Config("alembic.ini"), "head")       # migration-i test hoy, create_all na
    from scripts import ingest, seed
    from app.core.database import engine

    async def prepare():          # ek-i event loop e seed + ingest, tarpor pool khali (asyncpg er jonno dorkar)
        await seed.run()
        await ingest.run()
        await engine.dispose()

    asyncio.run(prepare())
    from app.main import app
    with TestClient(app) as c:
        yield c


def auth_headers(client, email, password):
    r = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def admin(client):
    return auth_headers(client, "admin@test.com", "AdminPass123")


@pytest.fixture(scope="session")
def buyer(client):
    body = {"email": "buyer@test.com", "password": "BuyerPass123", "full_name": "Test Buyer"}
    assert client.post("/api/v1/auth/register", json=body).status_code == 201
    return auth_headers(client, "buyer@test.com", "BuyerPass123")
