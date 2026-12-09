"""MCP server: 4 tool + 2 resource + 1 prompt. Same FlatAdvisorTools (real DB, ML model, RAG) use kore.
HTTP: FastAPI app er /mcp.   stdio: python -m app.mcp_server"""
import json

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from app.core.database import SessionLocal
from app.modules.chat.tools import FlatAdvisorTools
from app.modules.flats.repository import FlatRepository

mcp = FastMCP(
    "Dhaka Flat Advisor",
    instructions="Search Dhaka flats, estimate fair prices and read the flat-buying guide.",
    streamable_http_path="/mcp",
    # Render e Host header onrender.com hoy, tai local-only DNS-rebinding check bondho
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)


async def _run(tool: str, **kwargs):
    async with SessionLocal() as session:
        return await FlatAdvisorTools(session).run(tool, {k: v for k, v in kwargs.items() if v is not None})


@mcp.tool()
async def search_flats(location: str | None = None, min_size: int | None = None, max_size: int | None = None,
                       bedrooms: int | None = None, max_price: int | None = None,
                       status: str | None = None) -> dict:
    """Search flats. Returns total matches and the first 5 (sorted by price)."""
    return await _run("search_flats", location=location, min_size=min_size, max_size=max_size,
                      bedrooms=bedrooms, max_price=max_price, status=status)


@mcp.tool()
async def predict_price(location: str, size_sqft: int, bedrooms: int | None = None) -> dict:
    """Estimate a fair price range (low / estimate / high in BDT) for a flat."""
    return await _run("predict_price", location=location, size_sqft=size_sqft, bedrooms=bedrooms)


@mcp.tool()
async def area_stats(location: str | None = None) -> dict:
    """Average price and price per sqft by area."""
    return await _run("area_stats", location=location)


@mcp.tool()
async def search_knowledge(query: str, top_k: int = 3) -> dict:
    """Search the flat-buying guide (RAG). found=false means nothing relevant exists."""
    return await _run("search_knowledge", query=query, top_k=top_k)


@mcp.resource("flats://locations")
async def locations() -> str:
    """All Dhaka areas that have flat data."""
    async with SessionLocal() as session:
        return json.dumps(await FlatRepository(session).distinct_locations())


@mcp.resource("flats://area-stats")
async def all_area_stats() -> str:
    """Average prices for every area (JSON)."""
    async with SessionLocal() as session:
        return json.dumps(await FlatRepository(session).area_stats())


@mcp.prompt()
def analyze_flat_deal(location: str, size_sqft: int, asking_price_bdt: int) -> str:
    """Prompt template: is this asking price fair?"""
    return (f"A seller asks {asking_price_bdt} BDT for a {size_sqft} sqft flat in {location}, Dhaka. "
            "1) Call predict_price and area_stats. 2) Say whether the price looks low, fair or high and by how much. "
            "3) Call search_knowledge for the documents a buyer must check. "
            "4) Give a short checklist. Say that the data is a sample dataset and this is not legal advice.")
