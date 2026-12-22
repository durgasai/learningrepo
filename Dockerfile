FROM python:3.12-slim

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    PYTHONPATH=/app/src \
    PATH="/app/.venv/bin:${PATH}" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN python -m pip install --no-cache-dir uv==0.13.7 \
    && groupadd --system --gid 10001 newsagent \
    && useradd --system --uid 10001 --gid newsagent --home-dir /app newsagent

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY --chown=10001:10001 src ./src

USER 10001:10001

EXPOSE 8000

CMD ["python", "-m", "news_agent.ui"]
