FROM python:3.12-slim

WORKDIR /app

# Install system dependencies (required for OpenCV, Postgres, etc.)
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    libgl1 \
    libglib2.0-0 \
    wget \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000 8501

# Note: The startup command should be customized based on whether you are running the backend or frontend.
# E.g., CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
# or CMD ["streamlit", "run", "streamlit_app.py", "--server.port", "8501"]
