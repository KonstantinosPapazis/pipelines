FROM python:3.9-slim

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

COPY pyproject.toml .
# Use uv to install dependencies from pyproject.toml into the system environment
RUN uv pip install --system -r pyproject.toml

COPY main.py .

CMD ["python", "main.py"]
