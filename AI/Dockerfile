FROM python:3.11-slim

WORKDIR /app

# ── System dependencies ─────────────────────────────────────────────────────
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        ffmpeg \
        libgl1 \
        libglib2.0-0 \
        libgles2 \
        libegl1 \
    && rm -rf /var/lib/apt/lists/*

# ── Python dependencies ─────────────────────────────────────────────────────
COPY requirements-common.txt requirements-serve-pose.txt requirements-score.txt ./
ARG REQUIREMENTS=requirements-serve-pose.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r ${REQUIREMENTS}

# ── Application code ────────────────────────────────────────────────────────
COPY src ./src

ENV PYTHONPATH=/app/src
ENV PYTHONUNBUFFERED=1
ENV DATA_DIR=/app/data

# ── Default: FastAPI mode (override CMD for worker mode) ────────────────────
# FastAPI mode:
#   docker run -p 8000:8000 wannabe-ai
# Worker mode:
#   docker run wannabe-ai python -m ai.workers.serve_pose_worker --video ... --callback-url ...
CMD ["uvicorn", "ai.apps.serve_pose.main:app", "--host", "0.0.0.0", "--port", "8000"]
