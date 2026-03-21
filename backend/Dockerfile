# Multi-stage is not needed for backend — single stage is fine
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies needed by pdfplumber and PyMuPDF
RUN apt-get update && apt-get install -y \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies first (layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all backend source files
COPY . .

# The ml_engine directory with catalog.json and skill_graph.json
# is already inside the backend directory — it copies with the COPY above

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
