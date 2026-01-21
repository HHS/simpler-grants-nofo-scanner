FROM python:3.14-slim

WORKDIR /app

# Install Poetry
RUN pip install --no-cache-dir "poetry==2.2.1"

# Tell Poetry not to create a venv inside the container
RUN poetry config virtualenvs.create false

# 1) Copy only dependency manifests first (best caching)
COPY pyproject.toml poetry.lock README.md ./

# Install only deps (NOT the current project)
RUN poetry install --no-interaction --no-ansi --only main --no-root

# 2) Now copy the source code
COPY src ./src

# 3) Install the current project package (very fast now)
RUN poetry install --no-interaction --no-ansi --only main

# Cloud Run listens on $PORT
ENV PORT=8080
EXPOSE 8080

CMD ["gunicorn", "-w", "1", "--threads", "6", "-b", "0.0.0.0:8080", "nofo_scanner.app:create_app()"]
