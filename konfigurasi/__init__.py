"""Berkas paket konfigurasi proyek Dokuvia."""

from __future__ import annotations

# Aplikasi Celery dimuat saat paket diimpor agar tugas bersama dapat
# ditemukan oleh pekerja. Impor dibungkus agar Django tetap dapat dijalankan
# ketika Celery belum terpasang pada lingkungan tertentu.
try:
    from konfigurasi.celery import app as aplikasi_celery  # noqa: F401
except ImportError:  # pragma: no cover - Celery bersifat opsional pada pengembangan
    aplikasi_celery = None
