# Construire depuis la racine du dépôt : docker compose -f deploy/compose.yaml build
FROM python:3.12-slim-bookworm
COPY deploy/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --require-hashes -r /tmp/requirements.txt \
    && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin nebula
COPY src/nebula /app/nebula
# Deux réserves de mémoire au lieu d'une par fil : sinon le système ne reprend pas ce qu'un tour a libéré (NBL-D432).
ENV PYTHONPATH=/app PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 MALLOC_ARENA_MAX=2
USER 10001:10001
WORKDIR /donnees
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/sante', timeout=4)"]
ENTRYPOINT ["python", "-m", "nebula.service"]
CMD ["servir", "/donnees/partie", "--ecoute", "0.0.0.0"]
