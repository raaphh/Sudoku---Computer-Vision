# Image de l'API. Construite depuis la racine du repo : docker compose build api
FROM python:3.11-slim

# Dépendances système d'OpenCV
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
# Le package est installé dans site-packages : on lui indique où sont configs/ et models/
ENV SUDOKU_PROJECT_ROOT=/app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir ".[api]"

COPY api ./api
COPY configs ./configs
COPY models ./models

EXPOSE 8000
CMD ["uvicorn", "api.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
