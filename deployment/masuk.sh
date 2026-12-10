#!/bin/sh
# ---------------------------------------------------------------------------
# Skrip masuk kontainer Dokuvia.
# Menunggu basis data siap, menjalankan migrasi, mengumpulkan berkas statis,
# lalu menyerahkan kendali kepada perintah utama.
# ---------------------------------------------------------------------------
set -e

echo "Menunggu basis data tersedia..."

percobaan=0
sampai=30

while [ "$percobaan" -lt "$sampai" ]; do
    if python -c "
import os
import sys
import psycopg

try:
    psycopg.connect(
        dbname=os.environ.get('POSTGRES_DB', 'dokuvia'),
        user=os.environ.get('POSTGRES_USER', 'dokuvia'),
        password=os.environ.get('POSTGRES_PASSWORD', ''),
        host=os.environ.get('POSTGRES_HOST', 'localhost'),
        port=os.environ.get('POSTGRES_PORT', '5432'),
        connect_timeout=3,
    ).close()
except Exception:
    sys.exit(1)
" 2>/dev/null; then
        echo "Basis data siap."
        break
    fi

    percobaan=$((percobaan + 1))
    echo "Belum siap, percobaan $percobaan dari $sampai..."
    sleep 2
done

if [ "$percobaan" -ge "$sampai" ]; then
    echo "Basis data tidak dapat dihubungi. Periksa konfigurasi POSTGRES_*." >&2
    exit 1
fi

echo "Menjalankan migrasi basis data..."
python manage.py migrate --noinput

echo "Mengumpulkan berkas statis..."
python manage.py collectstatic --noinput --clear

echo "Menyerahkan kendali kepada perintah utama..."
exec "$@"
