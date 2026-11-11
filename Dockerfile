FROM python:3.10-slim

# Install system dependencies (Tesseract OCR for scanned PDFs)
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-eng \
    libpoppler-cpp-dev \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Hugging Face Spaces runs the container as uid 1000, so install and cache models as that user
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user PATH=/home/user/.local/bin:$PATH
WORKDIR /home/user/app

# CPU-only torch: the default Linux wheel pulls ~2 GB of CUDA libraries a CPU Space never uses
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --user torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir --user -r requirements.txt gunicorn

# Download HuggingFace models during build to cache them
RUN python -c "from transformers import AutoTokenizer, AutoModel, pipeline; \
AutoTokenizer.from_pretrained('law-ai/InLegalBERT'); \
AutoModel.from_pretrained('law-ai/InLegalBERT'); \
pipeline('summarization', model='sshleifer/distilbart-cnn-12-6', device=-1);"

# Copy the rest of the application
COPY --chown=user . .

ENV FLASK_APP=app.main:app \
    FLASK_ENV=production \
    PYTHONPATH=/home/user/app \
    LCA_PUBLIC=1

EXPOSE 7860

# One worker: /analyse/async keeps task state in process memory, and each worker loads its own models.
# $PORT is honored for platforms that assign one; 7860 is the Spaces Docker SDK convention.
CMD ["sh", "-c", "gunicorn --workers 1 --threads 4 --bind 0.0.0.0:${PORT:-7860} --timeout 300 app.main:app"]
