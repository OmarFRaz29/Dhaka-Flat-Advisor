from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app import models  # noqa: F401
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.errors import register_exception_handlers
from app.mcp_server.server import mcp

mcp_app = mcp.streamable_http_app()     # session_manager ekhan theke toiri hoy


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():     # MCP HTTP er jonno lagbe
        yield


app = FastAPI(
    title=settings.app_name, version="0.1.0", lifespan=lifespan,
    description="AI agent backend for first-time Dhaka flat buyers: search, fair-price estimate, "
                "buying guide (RAG), chat with tools, MCP server. Login: POST /api/v1/auth/login, "
                "then use the Authorize button.")
register_exception_handlers(app)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse("/app/")


app.include_router(api_router)
app.mount("/app", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="frontend")   # UI: /app/
app.mount("/", mcp_app)     # MCP HTTP endpoint: /mcp  (shob route er pore mount korte hoy)
