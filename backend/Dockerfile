FROM python:3.11-slim

WORKDIR /app

# Install system dependencies required for psycopg and network utils
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend application code
COPY . /app/backend

# Expose FastAPI default port
EXPOSE 8000

# Set Python path to ensure module imports resolve smoothly
ENV PYTHONPATH=/app

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
