# ---------------------------------------------------------------------------
# Dokuvia - Every Document. One Workspace.
# Copyright (C) 2026 Muhammad Arif Triyana
# Dirilis di bawah GNU AGPL-3.0.
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Tahap 1: membangun berkas CSS dengan Tailwind
# ---------------------------------------------------------------------------
FROM node:20-alpine AS pembangun_css

WORKDIR /bangun

# Manfaatkan lapisan cache: pasang dependensi lebih dahulu.
COPY package.json package-lock.json ./
RUN npm ci

COPY tailwind.config.js ./
COPY aset_statis/css/masuk.css ./aset_statis/css/masuk.css
COPY templat ./templat
COPY aplikasi ./aplikasi

RUN npx tailwindcss -i ./aset_statis/css/masuk.css -o ./aset_statis/css/dokuvia.css --minify


# ---------------------------------------------------------------------------
# Tahap 2: citra runtime
# ---------------------------------------------------------------------------
FROM python:3.13-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DJANGO_SETTINGS_MODULE=konfigurasi.pengaturan.produksi

# LibreOffice dipakai untuk konversi dokumen kantor, Tesseract untuk OCR.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libreoffice-writer \
        libreoffice-calc \
        libreoffice-impress \
        tesseract-ocr \
        tesseract-ocr-ind \
        tesseract-ocr-eng \
        libpq5 \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Pengguna tanpa hak istimewa.
RUN useradd --create-home --shell /bin/bash dokuvia

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt gunicorn==23.0.0

COPY . .
COPY --from=pembangun_css /bangun/aset_statis/css/dokuvia.css ./aset_statis/css/dokuvia.css

RUN mkdir -p /app/media /app/staticfiles /var/log/dokuvia \
    && chown -R dokuvia:dokuvia /app /var/log/dokuvia

COPY deployment/masuk.sh /masuk.sh
RUN chmod +x /masuk.sh

USER dokuvia

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD curl --fail --silent http://127.0.0.1:8000/kesehatan/ || exit 1

ENTRYPOINT ["/masuk.sh"]
CMD ["gunicorn", "konfigurasi.wsgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "3", \
     "--threads", "2", \
     "--timeout", "120", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]
