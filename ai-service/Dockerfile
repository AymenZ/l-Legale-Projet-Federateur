# Image du service IA. Construire depuis la racine : docker build -t ilegale-ai ./ai-service
# Avec un GPU NVIDIA : ajouter --build-arg TORCH_INDEX=https://download.pytorch.org/whl/cu124
# Ollama n'est pas dans l'image : il tourne à part (variable OLLAMA_HOST).
# --- Étape 1 : dépendances dans un environnement virtuel ---
FROM python:3.12-slim AS builder
ARG TORCH_INDEX=https://download.pytorch.org/whl/cpu
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --no-cache-dir torch==2.6.0 --index-url ${TORCH_INDEX}
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# --- Étape 2 : image finale, utilisateur non-root ---
FROM python:3.12-slim
WORKDIR /app
# HF_HOME : BGE-M3 y est téléchargé au premier démarrage ; monter un volume pour le conserver.
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/opt/venv/bin:$PATH" HF_HOME=/models
RUN groupadd -g 1001 app && useradd -u 1001 -g app -m -s /usr/sbin/nologin app \
    && mkdir -p /models && chown app:app /models
COPY --from=builder /opt/venv /opt/venv
COPY scripts ./scripts
COPY app ./app
USER app
EXPOSE 8001
HEALTHCHECK --interval=30s --timeout=5s --start-period=180s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8001/health', timeout=3)"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
