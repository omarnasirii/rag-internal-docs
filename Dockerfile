FROM python:3.11-slim

WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    unixodbc-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application code
COPY . .

# Expose ports
EXPOSE 8000 8501

# Default command (override in docker-compose or modal)
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]