# Image de l'API (FastAPI). Construire depuis la racine : docker build -t ilegale-backend ./backend
# --- Étape 1 : dépendances dans un environnement virtuel ---
FROM python:3.12-slim AS builder
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# --- Étape 2 : image finale, sans outil de compilation, utilisateur non-root ---
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/opt/venv/bin:$PATH"
RUN groupadd -g 1001 app && useradd -u 1001 -g app -M -s /usr/sbin/nologin app
COPY --from=builder /opt/venv /opt/venv
COPY alembic.ini .
COPY migrations ./migrations
COPY scripts ./scripts
COPY app ./app
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '8000') + '/health', timeout=3)"]
# Un seul worker : au démarrage, l'API marque en échec les analyses interrompues ; un second worker
# qui redémarre interromprait celles du premier.
# Les migrations passent avant le démarrage. PORT est imposé par certains hébergeurs (Render).
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
