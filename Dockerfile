# HireMatch AI — Hardened CPU-only Linux container for local or AWS EC2 deployment.
# Uses python:3.13-slim to match the verified local Python 3.13 runtime.
# Installs CPU-only PyTorch first to avoid ~3.5-4.5 GB of unused CUDA wheels,
# and pre-caches all-MiniLM-L6-v2 (~87 MB) into read-only /app/model_cache.

FROM python:3.13-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOME=/tmp \
    TMPDIR=/tmp \
    HF_HOME=/app/model_cache \
    SENTENCE_TRANSFORMERS_HOME=/app/model_cache \
    HIREMATCH_DATA_DIR=/app/data \
    HIREMATCH_DEMO_MODE=false \
    OMP_NUM_THREADS=2 \
    OPENBLAS_NUM_THREADS=2 \
    MKL_NUM_THREADS=2 \
    TOKENIZERS_PARALLELISM=false \
    PORT=8501 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_SERVER_MAX_UPLOAD_SIZE=5 \
    STREAMLIT_SERVER_FILE_WATCHER_TYPE=none \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    STREAMLIT_SERVER_ENABLE_XSRF_PROTECTION=true \
    STREAMLIT_CLIENT_SHOW_ERROR_DETAILS=none

# libgomp1 provides OpenMP runtime support used by CPU PyTorch / scikit-learn.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install CPU-only PyTorch before requirements.txt so pip skips CUDA wheels.
COPY requirements.txt .
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch \
    && pip install --no-cache-dir -r requirements.txt

# Pre-download and cache all-MiniLM-L6-v2 once during image build.
RUN mkdir -p /app/model_cache \
    && python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# Switch to offline mode at runtime so startup never stalls on HF Hub checks.
ENV HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1

# Copy runtime application assets owned by root (read-only to appuser at runtime).
COPY --chown=root:root app.py ./
COPY --chown=root:root pages/ ./pages/
COPY --chown=root:root src/ ./src/
COPY --chown=root:root .streamlit/ ./.streamlit/

# Create unprivileged non-login user; grant write access ONLY to /app/data.
RUN useradd --no-create-home --home-dir /tmp --shell /usr/sbin/nologin appuser \
    && mkdir -p /app/data/jobs \
    && chown -R appuser:appuser /app/data \
    && chmod 700 /app/data /app/data/jobs \
    && chmod -R a-w /app/app.py /app/pages /app/src /app/.streamlit /app/model_cache

USER appuser

VOLUME ["/app/data"]
EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import os, urllib.request; port = os.environ.get('PORT', '8501'); urllib.request.urlopen(f'http://127.0.0.1:{port}/_stcore/health', timeout=3)" || exit 1

# exec ensures Streamlit is PID 1 and receives SIGTERM cleanly to flush SQLite WAL.
CMD ["sh", "-c", "exec streamlit run app.py --server.address=0.0.0.0 --server.port=${PORT:-8501} --server.headless=true"]
