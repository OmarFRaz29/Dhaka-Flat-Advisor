import asyncio

import pytest


def chat(client, headers, message, **extra):
    r = client.post("/api/v1/chat", json={"message": message, **extra}, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def test_chat_uses_search_tool_from_database(client, buyer):
    r = chat(client, buyer, "Gulshan e 1800 sqft er flat koyta ache?")
    assert [t["name"] for t in r["tool_calls"]] == ["search_flats"]
    total = r["tool_calls"][0]["result"]["total"]
    assert total > 0 and f"{total} matching" in r["reply"]


def test_chat_multi_turn_remembers_area_and_size(client, buyer):
    first = chat(client, buyer, "Show flats in Dhanmondi around 2000 sqft")
    second = chat(client, buyer, "ar price koto hobe?", conversation_id=first["conversation_id"])
    assert second["conversation_id"] == first["conversation_id"]
    call = second["tool_calls"][0]
    assert call["name"] == "predict_price" and call["arguments"]["location"] == "Dhanmondi"
    assert "Estimated price" in second["reply"]


def test_chat_accepts_client_history(client, buyer):
    history = [{"role": "user", "content": "I like Uttara, 1700 sqft"}, {"role": "assistant", "content": "ok"}]
    r = chat(client, buyer, "what is the price?", history=history)
    assert r["tool_calls"][0]["arguments"]["location"] == "Uttara"


def test_chat_rag_answer_and_nothing_found(client, buyer):
    ok = chat(client, buyer, "Which documents should I check, mutation and khatian?")
    assert ok["tool_calls"][0]["name"] == "search_knowledge" and ok["tool_calls"][0]["result"]["found"] is True
    assert "not legal advice" in ok["reply"]
    none = chat(client, buyer, "Is my lawyer's cricket world cup tax legal?")
    assert none["tool_calls"][0]["result"]["found"] is False
    assert "couldn't find" in none["reply"]


def test_conversations_are_private(client, buyer, admin):
    cid = chat(client, buyer, "flats in Mirpur")["conversation_id"]
    assert client.get(f"/api/v1/chat/conversations/{cid}/messages", headers=buyer).status_code == 200
    assert client.get(f"/api/v1/chat/conversations/{cid}/messages", headers=admin).status_code == 404
    assert client.post("/api/v1/chat", json={"message": "hi", "conversation_id": cid}, headers=admin).status_code == 404
    assert client.post("/api/v1/chat", json={"message": "hi"}).status_code == 401


def test_knowledge_search_and_admin_ingest(client, buyer, admin):
    hit = client.post("/api/v1/knowledge/search", json={"query": "land title deed dolil and RAJUK approval"},
                      headers=buyer).json()
    assert hit["found"] and hit["results"][0]["score"] >= 0.2
    miss = client.post("/api/v1/knowledge/search", json={"query": "who won the cricket world cup final"},
                       headers=buyer).json()
    assert miss["found"] is False and miss["results"] == []
    body = {"source": "t.md", "title": "T", "text": "Parking space rules and service charge notes. " * 5}
    assert client.post("/api/v1/knowledge/ingest", json=body, headers=buyer).status_code == 403
    assert client.post("/api/v1/knowledge/ingest", json=body, headers=admin).status_code == 201


def test_price_prediction_fallback_then_trained_model(client, buyer, monkeypatch):
    req = {"location": "Gulshan", "size_sqft": 1800, "bedrooms": 3}
    r = client.post("/api/v1/predictions/price", json=req, headers=buyer).json()
    assert r["method"] == "area_average_fallback" and r["low_bdt"] < r["estimate_bdt"] < r["high_bdt"]

    from scripts.train_model import train
    from app.core.config import settings
    metrics = train(out_path=settings.model_path)
    assert metrics["median_MAPE_pct"] < 15 and 60 <= metrics["range_coverage_pct"] <= 95, metrics
    ml = client.post("/api/v1/predictions/price", json=req, headers=buyer).json()
    assert ml["method"] == "ml_quantile_model" and ml["low_bdt"] <= ml["estimate_bdt"] <= ml["high_bdt"]
    assert ml["assumptions"]["floor"] == 6          # user na dile ki dhorlam seta dekhay
    big = client.post("/api/v1/predictions/price", json={**req, "size_sqft": 2800}, headers=buyer).json()
    jat = client.post("/api/v1/predictions/price", json={**req, "location": "Jatrabari"}, headers=buyer).json()
    assert big["estimate_bdt"] > ml["estimate_bdt"] > jat["estimate_bdt"]
    nf = client.post("/api/v1/predictions/price", json={**req, "location": "Mars"}, headers=buyer)
    assert nf.status_code == 404


def test_mcp_tools_resource_prompt_and_http(client):
    from app.mcp_server.server import mcp
    tools = asyncio.run(mcp.list_tools())
    assert {t.name for t in tools} >= {"search_flats", "predict_price", "area_stats", "search_knowledge"}
    assert [str(r.uri) for r in asyncio.run(mcp.list_resources())] == ["flats://locations", "flats://area-stats"]
    assert [p.name for p in asyncio.run(mcp.list_prompts())] == ["analyze_flat_deal"]

    # Real HTTP /mcp: initialize -> tools/call (real database e jay)
    accept = {"Accept": "application/json, text/event-stream"}
    init = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}
    r = client.post("/mcp", json=init, headers=accept)
    assert r.status_code == 200 and "Dhaka Flat Advisor" in r.text
    headers = {**accept, "mcp-session-id": r.headers["mcp-session-id"], "mcp-protocol-version": "2025-03-26"}
    client.post("/mcp", json={"jsonrpc": "2.0", "method": "notifications/initialized"}, headers=headers)
    call = {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": "search_flats", "arguments": {"location": "Uttara", "bedrooms": 3}}}
    r = client.post("/mcp", json=call, headers=headers)
    assert r.status_code == 200 and "Uttara" in r.text and "isError\":true" not in r.text.replace(" ", "")
    call["params"] = {"name": "search_knowledge", "arguments": {"query": "documents mutation khatian"}}
    call["id"] = 3
    assert "found" in client.post("/mcp", json=call, headers=headers).text
