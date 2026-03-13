FROM python:3.11-slim

WORKDIR /app

# Install system deps and uv
RUN apt-get update && \
    apt-get install -y --no-install-recommends android-tools-adb curl && \
    curl -LsSf https://astral.sh/uv/install.sh | sh && \
    rm -rf /var/lib/apt/lists/*
ENV PATH="/root/.local/bin:$PATH"

# Install Python dependencies
COPY pyproject.toml .
ENV UV_HTTP_TIMEOUT=300
RUN uv pip install --system -e .

# Copy application code
COPY . .

# Create storage directories
RUN mkdir -p /app/storage/apks /app/storage/screenshots

EXPOSE 8026

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8026"]
