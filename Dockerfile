FROM python:3.12-slim

# uv (uv.lock theke exact version install korar jonno)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app
ENV PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PATH="/app/.venv/bin:$PATH"

# 1) dependency layer (code change hole abar install hobe na)
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

# 2) app code
COPY . .

# Price model image er vitor-i train kore rakhi (build-time dummy env, runtime e abar train lagbe na)
RUN SECRET_KEY=build-time-only-key-build-time-only-key DATABASE_URL=sqlite+aiosqlite:///./build.db \
    python -m scripts.train_model && rm -f build.db

RUN useradd -m appuser && chown -R appuser /app
USER appuser

EXPOSE 8000
CMD ["python", "-m", "scripts.entrypoint"]
