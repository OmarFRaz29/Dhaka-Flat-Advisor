# Git guide (small commits, clear messages, no secrets)

```bash
git init
git branch -M main
# Check: these must NOT appear in `git status` (they are in .gitignore): .env  .venv  *.db  __pycache__  data/models

git add pyproject.toml uv.lock .gitignore .env.example && git commit -m "chore: project setup with uv and settings template"
git add app/core app/api alembic.ini alembic scripts/init_env.py && git commit -m "feat: core config, async database and error handling"
git add app/models.py app/modules/auth && git commit -m "feat: JWT auth with roles (admin, buyer)"
git add app/modules/flats data/dhaka_flats_dataset.csv scripts/seed.py && git commit -m "feat: flats CRUD with filters, sorting and pagination"
git add app/modules/predictions scripts/train_model.py && git commit -m "feat: quantile price prediction model"
git add app/integrations/embeddings app/modules/knowledge data/knowledge scripts/ingest.py && git commit -m "feat: RAG with pgvector and ingest script"
git add app/integrations/llm app/modules/chat && git commit -m "feat: LLM chat with tool calling (mock, Groq, OpenAI, Anthropic)"
git add app/mcp_server app/main.py && git commit -m "feat: MCP server over HTTP and stdio"
git add app/static && git commit -m "feat: web UI (flats, price check, assistant, admin)"
git add tests && git commit -m "test: API, AI, MCP and frontend tests"
git add Dockerfile docker-compose.yml .dockerignore render.yaml scripts/entrypoint.py && git commit -m "feat: Docker, compose and Render blueprint"
git add README.md GIT_COMMITS.md docs setup.bat run.bat requirements.txt && git commit -m "docs: README, Windows scripts and video guide"
git status   # should say: nothing to commit, working tree clean

git remote add origin https://github.com/<you>/<repo>.git
git push -u origin main
```
If a real API key was ever committed, rotate it (create a new key and delete the old one).
