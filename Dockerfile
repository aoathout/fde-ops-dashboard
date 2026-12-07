FROM python:3.12-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /uvx /bin/

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PYTHON=python3 \
    PATH="/app/.venv/bin:$PATH" \
    HOST=0.0.0.0 \
    PORT=8000

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
COPY data/snapshots ./data/snapshots
COPY data/customer ./data/customer
COPY evals/fixtures ./evals/fixtures
RUN uv sync --frozen --no-dev

EXPOSE 8000

CMD ["ops-dashboard"]
