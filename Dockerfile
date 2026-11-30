FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY stepsignal ./stepsignal
COPY scripts ./scripts
COPY data ./data
COPY data/industrial.yaml data/pilot.yaml ./defaults/

RUN python -m pip install --no-cache-dir -e . && chmod +x scripts/entrypoint.sh

# .env НЕ копируется в образ: секреты передаются через env_file в compose.
HEALTHCHECK --interval=5m --timeout=10s --start-period=60s --retries=3 \
    CMD python scripts/healthcheck.py || exit 1

ENTRYPOINT ["/app/scripts/entrypoint.sh"]
CMD ["python", "-m", "stepsignal.bot"]
