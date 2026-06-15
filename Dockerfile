# Optional container image for running the pipeline itself.
# The default workflow (see Makefile) runs the pipeline on the host with `uv`,
# but this image lets you run it fully containerized if you prefer.
FROM python:3.12-slim

# Install uv (fast package manager)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first for better layer caching.
COPY pyproject.toml ./
RUN uv pip install --system --no-cache .

# Copy the source.
COPY pipeline/ ./pipeline/
COPY scripts/ ./scripts/

CMD ["python", "-m", "pipeline.main"]
