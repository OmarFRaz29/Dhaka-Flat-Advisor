"""Groq (OpenAI-compatible) client: asol network chhara, httpx MockTransport diye test."""
import json

import httpx
import pytest

from tests.test_ai_features import chat


def _patch_httpx(monkeypatch, handler):
    real = httpx.AsyncClient

    class Fake(real):
        def __init__(self, *args, **kwargs):
            kwargs.pop("transport", None)
            super().__init__(*args, transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", Fake)


@pytest.fixture()
def groq(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "llm_provider", "groq")
    monkeypatch.setattr(settings, "llm_api_key", "gsk_test")
    monkeypatch.setattr(settings, "llm_model", None)
    monkeypatch.setattr(settings, "llm_base_url", None)


def test_groq_full_tool_loop(client, buyer, groq, monkeypatch):
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        seen.append((str(request.url), request.headers["authorization"], body))
        if not any(m["role"] == "tool" for m in body["messages"]):       # round 1: model tool chay
            return httpx.Response(200, json={"choices": [{"message": {"role": "assistant", "content": None,
                "tool_calls": [{"id": "call_1", "type": "function", "function": {
                    "name": "search_flats", "arguments": json.dumps({"location": "Uttara", "bedrooms": 3})}}]}}]})
        return httpx.Response(200, json={"choices": [{"message": {"role": "assistant",
                                                                  "content": "Uttara te flat ache."}}]})

    _patch_httpx(monkeypatch, handler)
    r = chat(client, buyer, "Uttara te 3 bedroom flat ache?")
    assert r["reply"] == "Uttara te flat ache."
    assert r["tool_calls"][0]["name"] == "search_flats" and r["tool_calls"][0]["result"]["total"] > 0   # real DB
    url, auth, first = seen[0]
    assert url == "https://api.groq.com/openai/v1/chat/completions" and auth == "Bearer gsk_test"
    assert first["model"] == "openai/gpt-oss-120b"
    assert first["reasoning_effort"] == "low" and first["include_reasoning"] is False
    assert {t["function"]["name"] for t in first["tools"]} >= {"search_flats", "predict_price", "search_knowledge"}
    second = seen[1][2]["messages"]
    assert second[-1]["role"] == "tool" and json.loads(second[-1]["content"])["total"] > 0   # result model ke ferot


def test_groq_rate_limit_is_friendly_429(client, buyer, groq, monkeypatch):
    _patch_httpx(monkeypatch, lambda req: httpx.Response(429, headers={"retry-after": "12"}, json={"error": {}}))
    r = client.post("/api/v1/chat", json={"message": "flats in Gulshan"}, headers=buyer)
    assert r.status_code == 429
    assert r.json()["error"]["code"] == "rate_limited" and "12 seconds" in r.json()["error"]["message"]


def test_groq_retries_tool_use_failed_once_then_502(client, buyer, groq, monkeypatch):
    calls = []

    def handler(req):
        calls.append(1)
        return httpx.Response(400, json={"error": {"code": "tool_use_failed", "message": "bad tool call"}})

    _patch_httpx(monkeypatch, handler)
    r = client.post("/api/v1/chat", json={"message": "flats in Gulshan"}, headers=buyer)
    assert len(calls) == 2 and r.status_code == 502
    assert r.json()["error"]["code"] == "upstream_error" and "bad tool call" not in r.text


def test_settings_require_groq_key_and_fix_db_url():
    from pydantic import ValidationError
    from app.core.config import Settings
    base = dict(secret_key="x" * 40, database_url="postgresql://u:p@h/db?sslmode=require")
    with pytest.raises(ValidationError):
        Settings(_env_file=None, llm_provider="groq", **base)
    ok = Settings(_env_file=None, llm_provider="groq", llm_api_key="gsk_x", **base)
    assert ok.database_url.startswith("postgresql+asyncpg://") and "ssl=require" in ok.database_url
    assert "sslmode" not in ok.database_url


def test_tei_embedder_uses_prefixes(monkeypatch):
    import asyncio
    from app.integrations.embeddings.tei_embedder import TEIEmbedder
    sent = {}

    def handler(req):
        sent.update(json.loads(req.content), url=str(req.url))
        return httpx.Response(200, json=[[0.1] * 384])

    _patch_httpx(monkeypatch, handler)
    out = asyncio.run(TEIEmbedder("http://embeddings:80").embed(["mutation?"], query=True))
    assert sent["url"].rstrip("/") in ("http://embeddings/embed", "http://embeddings:80/embed") and sent["inputs"] == ["query: mutation?"]
    assert len(out[0]) == 384
