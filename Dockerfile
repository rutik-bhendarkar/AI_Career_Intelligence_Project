FROM python:3.12-slim AS model-export
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=-1 USE_TF=0 USE_TORCH=1 OMP_NUM_THREADS=1 TF_NUM_INTRAOP_THREADS=1 TF_NUM_INTEROP_THREADS=1
WORKDIR /app
COPY requirements-export.txt ./
RUN pip install --no-cache-dir -r requirements-export.txt
COPY scripts/prefetch_sbert.py scripts/export_onnx.py ./scripts/
RUN python scripts/prefetch_sbert.py
COPY models ./models
COPY ai ./ai
COPY tests/ai/test_onnx_parity.py ./tests/ai/test_onnx_parity.py
RUN python scripts/export_onnx.py --sbert /app/model-cache/sbert --output /app/onnx-models && \
    SBERT_MODEL_PATH=/app/model-cache/sbert ONNX_PARITY_DIR=/app/onnx-models HF_HUB_OFFLINE=1 python -m pytest tests/ai/test_onnx_parity.py -q

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=-1 \
    USE_TF=0 USE_TORCH=0 \
    OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TF_NUM_INTRAOP_THREADS=1 \
    TF_NUM_INTEROP_THREADS=1 TOKENIZERS_PARALLELISM=false HF_HOME=/app/.cache/huggingface
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends poppler-utils tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*
COPY requirements-production.txt ./
RUN pip install --no-cache-dir -r requirements-production.txt && pip check
COPY --from=model-export /app/onnx-models /app/onnx-models
COPY --from=model-export /app/model-cache/sbert/tokenizer.json /app/model-cache/sbert/tokenizer.json
ENV CAREER_ONNX_DIR=/app/onnx-models SBERT_MODEL_PATH=/app/model-cache/sbert HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
COPY ai ./ai
COPY backend ./backend
COPY datasets ./datasets
COPY models ./models
RUN useradd --create-home app && mkdir -p /app/.cache/huggingface && chown -R app:app /app/.cache
USER app
CMD ["sh", "-c", "exec python -m uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
