FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install dependencies first (better layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY agent/ ./agent/

# Non-root user for security
RUN adduser --disabled-password --no-create-home monitor
USER monitor

# Entry point
CMD ["python", "-m", "agent.main"]
