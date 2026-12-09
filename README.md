# Dhaka Flat Advisor

AI agent backend (FastAPI, PostgreSQL + pgvector, LLM tool calling, RAG, MCP) plus a web UI. It helps **first-time
flat buyers in Dhaka** search flats, check whether a price is fair, and understand the documents and steps of buying.

**Submission links** (paste before submitting)
- Git repo: `<link>`
- Google Drive video: `<link>`
- Live Swagger (Render): `https://<your-service>.onrender.com/docs`

## What the agent does
- **Search**: "Gulshan e 1800 sqft er flat koyta ache?" reads the real `flats` table (filters, count, top matches).
- **Fair price**: a quantile ML model returns a price **range** (low / estimate / high) and lists what it assumed.
- **Buying guide (RAG)**: answers about documents, legal checks and hidden costs from ingested guide chunks. If nothing
  relevant is found it says so instead of guessing.
- **Multi-turn chat** with tool calling, stored per user. **MCP server** exposes the same tools to other AI clients.
- **Web UI** at `/app/`: login/register, flat cards with filters + map, price check with range bar, chat assistant, admin panel.

## Who it is for, and the business model (sellable project)
- **Target customer**: small and mid-size real estate agencies / developers in Dhaka who list flats and want a
  trustworthy assistant on their own site. End users: first-time buyers.
- **Problem**: buyers only see the seller's asking price, have no fair-price check and do not know which documents to
  verify. Agencies lose leads and spend hours answering the same phone questions.
- **Business model**: monthly subscription per agency (admin panel for listings + embedded assistant); free tier for
  buyers; optional per-lead fee.
- **Why pay**: better than Facebook pages, phone calls and Excel: instant availability, a fair-price range and a
  document checklist, 24/7.
- **Roles**: `admin` (agency staff, manages listings and the knowledge base) and `buyer` (searches, chats).
- **Honest limitation**: the shipped dataset is synthetic sample data. Replace it with real listings before selling.

## Quick start on Windows (virtual environment `.venv`)
Needs Python 3.11+ (`python --version`). **Easiest:** double-click `setup.bat`, then `run.bat`.
`setup.bat` creates the `.venv` virtual environment, installs everything, creates `.env`, migrates the database,
seeds data, ingests the guide and trains the price model. It uses `uv` if you have it, otherwise `python -m venv` + `pip`.

Manual (Git Bash / PowerShell):
```bash
python -m venv .venv
source .venv/Scripts/activate            # Git Bash.   cmd: .venv\Scripts\activate   PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m scripts.init_env               # creates .env with a random SECRET_KEY
python -m alembic upgrade head           # creates tables (Alembic migrations)
python -m scripts.seed                   # admin user + 500 flats
python -m scripts.ingest                 # chunk + embed the guide into knowledge_chunks (RAG)
python -m scripts.train_model            # trains the price model (optional, a fallback exists)
python -m uvicorn app.main:app --reload
```
With uv instead: `uv sync` then prefix the commands with `uv run`. (PowerShell blocks activation? run
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or use Git Bash / cmd.)

Open **http://127.0.0.1:8000/app/** (UI) or **http://127.0.0.1:8000/docs** (Swagger).
Admin login: `ADMIN_EMAIL` / `ADMIN_PASSWORD` from `.env` (default `admin@example.com` / `ChangeMe-Admin-123`). Change it before deploying.
Default database is SQLite (`flats.db`). The app refuses to start if `SECRET_KEY` or `DATABASE_URL` is missing.

## Free Groq API (no paid key needed)
1. Create a free key at https://console.groq.com/keys (no credit card).
2. In `.env`: `LLM_PROVIDER=groq` and `LLM_API_KEY=gsk_...`, then restart the server.

Checked against Groq's docs in Dec 2026: Llama 3.3 70B and Llama 3.1 8B are now **Enterprise only**, so the default is
`openai/gpt-oss-120b` (set `LLM_MODEL=openai/gpt-oss-20b` for a faster one). Free plan limits for these models: 30 requests/min,
1,000 requests/day, **8,000 tokens/min**, 200,000 tokens/day. One chat turn makes 2 model calls, so about 2-3 turns a minute
fit. When the limit is hit the UI shows "free-tier limit reached, wait N seconds" (HTTP 429), nothing crashes.
Limits change, check https://console.groq.com/docs/rate-limits. Groq has no embeddings API, so RAG uses local embeddings
(below). `LLM_PROVIDER=mock` (default) needs no key and always works for tests and demos.

## Docker (optional)
```bash
python -m scripts.init_env && docker compose up --build
```
Starts **PostgreSQL + pgvector**, the **embedding service** (Hugging Face TEI, `multilingual-e5-small`, free, understands
Bangla) and the **API + UI** on http://localhost:8000. The first start downloads the embedding model (a few minutes);
the API waits for it, migrates, seeds and ingests automatically.
Switching `EMBEDDING_PROVIDER` (hash / tei / openai) changes the vectors: run `scripts.ingest` again.

## Deploy on Render (free)
1. Push the repo to GitHub (see `GIT_COMMITS.md`). In Render: **New + > Blueprint**, pick the repo (`render.yaml`).
2. When asked, set `ADMIN_PASSWORD` and `LLM_API_KEY` (your Groq key). `SECRET_KEY` and `DATABASE_URL` are filled automatically.
3. Open `https://<service>.onrender.com/docs` for the live Swagger link.
Free-tier notes: the service sleeps after about 15 minutes idle (first request is slow) and the free Postgres expires after 30 days.
Render uses the `hash` embedder (TEI is too heavy for the free plan).

## Endpoints (all under `/api/v1`)
| Method | Path | Who |
|---|---|---|
| POST | /auth/register, /auth/login | public |
| GET | /auth/me | logged in |
| GET | /flats (filters), /flats/{id}, /flats/meta/locations, /flats/meta/area-stats | logged in |
| POST, PUT, PATCH, DELETE | /flats, /flats/{id} | admin |
| POST | /predictions/price | logged in |
| POST | /chat, GET /chat/conversations, GET /chat/conversations/{id}/messages | logged in (own data) |
| POST | /knowledge/search | logged in |
| POST | /knowledge/ingest | admin |
| GET | /health | public |
| POST | /mcp | MCP over HTTP (stdio: `python -m app.mcp_server`) |

Status codes: 201 create, 404 missing, 409 duplicate, 401 bad/expired token, 403 wrong role, 422 bad input, 429 AI rate limit.
Errors look like `{"error": {"code": "...", "message": "..."}}`, never a stack trace.

### Example requests (Git Bash)
```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/v1/auth/login -d "username=admin@example.com&password=ChangeMe-Admin-123" \
  | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl "http://127.0.0.1:8000/api/v1/flats?location=Gulshan&min_size=1500&max_size=2000&sort_by=price_bdt&limit=3" -H "Authorization: Bearer $TOKEN"

curl -X POST http://127.0.0.1:8000/api/v1/flats -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"project_name":"Demo Tower","builder_name":"Concord","location":"Gulshan","latitude":23.79,"longitude":90.41,"status":"Complete","handover_year":2021,"size_sqft":1800,"bedrooms":3,"bathrooms":3,"balconies":2,"floor":5,"facing":"South","lift":true,"parking":true,"price_bdt":15000000}'

curl -X POST http://127.0.0.1:8000/api/v1/chat -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"message":"Gulshan e 1800 sqft er flat koyta ache?"}'
```

## Data flows
1. **API**: client → controller (`/api/v1`) → `Depends` (DB session, current user, role) → service → repository → database → Pydantic response.
2. **Chat + tools**: `chat/controller` → `chat/service` → `integrations/llm/` → the model asks for a tool → `chat/tools.py` runs it (flats repo, ML model, RAG) → result goes back to the model → answer.
3. **RAG**: `scripts/ingest` chunks `data/knowledge/*.md` → embeds → `knowledge_chunks` (pgvector). A question is embedded, the nearest chunks are fetched (`<=>` cosine), the answer uses them, or says nothing was found (`RAG_MIN_SCORE`).
4. **MCP**: client → `/mcp` (HTTP) or `python -m app.mcp_server` (stdio) → tool / resource / prompt → same `FlatAdvisorTools` → database.
5. **Auth**: register hashes the password (bcrypt). Login returns a JWT with an expiry. Every request checks the token and reads the **role from the database**.

## Structure
```
app/
  core/            config (pydantic-settings), database (async SQLAlchemy), security, errors, types
  api/v1/router.py all routers under /api/v1
  modules/         auth, flats, chat, knowledge, predictions: controller, service, repository, schemas, models, dependencies
  integrations/    llm (mock, groq/openai-compatible, anthropic), embeddings (hash, tei, openai)
  mcp_server/      MCP tools, resources, prompt
  static/          web UI (plain HTML/CSS/JS, no build step)
alembic/           migrations (no create_all)      scripts/  init_env, seed, ingest, train_model, entrypoint
data/              flats CSV, knowledge/*.md       tests/    pytest (SQLite, or PostgreSQL via TEST_DATABASE_URL)
Dockerfile, docker-compose.yml, render.yaml, setup.bat, run.bat
```

## Tests
```bash
python -m pytest                                       # SQLite
TEST_DATABASE_URL=postgresql+asyncpg://... python -m pytest   # PostgreSQL + pgvector (PowerShell: $env:TEST_DATABASE_URL="...")
```
(`pip install pytest` first when using the plain `pip` setup.)

## Notes
- The price model is trained on the synthetic dataset; the range is a 10th to 90th percentile estimate (about 74% coverage on a hold-out set).
- The buying guide is general information, not legal advice. Have a lawyer verify the documents.
#   D h a k a - F l a t - A d v i s o r  
 