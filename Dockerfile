# AASE Operator Console (live.py)
#
# One image for every target. The server binds $PORT when the platform sets
# one (Render, Railway, Fly) and 7860 otherwise (Hugging Face Spaces default).
#
#   docker build -t aase .
#   docker run -p 8000:8000 -e PORT=8000 -e GROQ_API_KEY=... aase
#
# GROQ_API_KEY is never baked into the image. Set it as a platform secret.

FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=7860

WORKDIR /app

# Dependencies first, so edits to application code reuse this layer.
COPY requirements-deploy.txt .
RUN pip install --no-cache-dir -r requirements-deploy.txt

COPY . .

# Chroma's persistent store is gitignored, so the directory may not exist.
# The ledger starts empty on a fresh deploy, which is the intended behaviour:
# an empty collection carries no embedder stamp, so the hash embedder is
# accepted rather than refused as incompatible.
RUN mkdir -p data/memory_store

EXPOSE 7860

CMD ["sh", "-c", "exec uvicorn live:app --host 0.0.0.0 --port ${PORT:-7860}"]
