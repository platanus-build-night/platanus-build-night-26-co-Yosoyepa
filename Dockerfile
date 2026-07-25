FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

COPY product/api/pyproject.toml product/api/uv.lock ./product/api/
RUN uv sync --directory product/api --frozen --no-dev --no-install-project

COPY product/api ./product/api
COPY product/contracts ./product/contracts
RUN uv sync --directory product/api --frozen --no-dev

CMD ["sh", "-c", "exec uv run --directory product/api --frozen --no-sync uvicorn cloudpath_api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
