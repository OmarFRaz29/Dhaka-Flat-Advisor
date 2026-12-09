# Video guide (5-10 minutes, your own voice, show the editor and the running app)

**1. Overview (about 1.5 min)**: who it is for (agencies and first-time buyers), the problem (no fair-price check, unclear documents),
the main features. Show the UI: login, flats + filters + map, price check, assistant.

**2. Data flows (about 3 min), point at the real code**
1. API: `modules/flats/controller.py` → `dependencies.py` → `service.py` → `repository.py` → Pydantic `schemas.py`.
2. Chat + tools: `modules/chat/service.py` (the tool loop) → `integrations/llm/openai_client.py` → `modules/chat/tools.py` → repositories.
3. RAG: `scripts/ingest.py` → `knowledge/service.py` (chunk_text, embed) → `knowledge/repository.py` (`<=>` query) → "found: false" path.
4. MCP: `mcp_server/server.py` (tools, resource, prompt), `/mcp` mount in `main.py`, stdio via `python -m app.mcp_server`.
5. Auth: `auth/service.py` (bcrypt, same login error), `core/security.py` (JWT + expiry), `auth/dependencies.py` (role read from DB).

**3. Live demo (about 2 min)**: log in as buyer, run a search; price check; chat "Gulshan e 1800 sqft er flat koyta ache?" (open the
tool badge), then "ar price koto hobe?" (multi-turn), then "What documents should I check?" (RAG) and a question the guide
does not cover (it says it found nothing). Swagger: try a 403 (buyer POST /flats) and an admin create. Show MCP (`/mcp` or an MCP client).

**4. Your own code (about 2 min)**: why controller / service / repository layers, why Alembic instead of `create_all`, why the role is read from
the database (a token cannot be used after a role change), why `found: false` exists (no made-up legal answers), why quantile regression (range, not one number).

Tips: say that Groq's free tier has token limits and the app handles the 429 politely. Show `.env.example` and that `.env` is not in Git.
