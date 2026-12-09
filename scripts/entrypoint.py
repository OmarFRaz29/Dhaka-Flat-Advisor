"""Container (Docker/Render) start script: DB wait -> migrate -> seed -> ingest -> uvicorn.
Local e-o chalano jay: python -m scripts.entrypoint"""
import asyncio
import os
import subprocess
import sys
import time
from pathlib import Path

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings


def step(msg: str) -> None:
    print(f"[entrypoint] {msg}", flush=True)


def run(*module_args: str) -> None:
    subprocess.run([sys.executable, "-m", *module_args], check=True)


async def _scalar(sql: str):
    engine = create_async_engine(settings.database_url)
    try:
        async with engine.connect() as conn:
            return (await conn.execute(text(sql))).scalar()
    finally:
        await engine.dispose()


def wait_for_db(tries: int = 40) -> None:
    for i in range(tries):
        try:
            asyncio.run(_scalar("SELECT 1"))
            return
        except Exception as exc:                      # DB ekhono ready na
            step(f"waiting for database ({i + 1}/{tries}): {type(exc).__name__}")
            time.sleep(2)
    raise SystemExit("database never became ready")


def wait_for_embeddings(max_seconds: int = 600) -> None:
    if settings.embedding_provider != "tei":
        return
    deadline = time.time() + max_seconds              # prothom bar model download hote kichu minute lage
    while time.time() < deadline:
        try:
            if httpx.get(f"{settings.embedding_tei_url.rstrip('/')}/health", timeout=3).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        step("waiting for the embedding service (first start downloads the model)...")
        time.sleep(5)
    raise SystemExit("embedding service never became ready")


def main() -> None:
    wait_for_db()
    step("running migrations")
    run("alembic", "upgrade", "head")
    if os.getenv("RUN_SEED", "true").lower() in ("1", "true", "yes"):
        step("seeding admin + flats (skips what already exists)")
        run("scripts.seed")
        if asyncio.run(_scalar("SELECT COUNT(*) FROM knowledge_chunks")) == 0:
            wait_for_embeddings()
            step("ingesting the buying guide (RAG)")
            run("scripts.ingest")
    if not Path(settings.model_path).exists():
        step("training the price model")
        run("scripts.train_model")
    port = os.getenv("PORT", "8000")
    step(f"starting server on port {port}")
    os.execvp(sys.executable, [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", port])


if __name__ == "__main__":
    main()
