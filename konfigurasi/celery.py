"""
Aplikasi Celery Dokuvia.

Modul ini menyediakan objek ``app`` yang dipakai oleh perintah
``celery -A konfigurasi worker`` dan ``celery -A konfigurasi beat``.
Tanpa modul ini, mode antrean ``seleri`` tidak dapat dijalankan.
"""

from __future__ import annotations

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "konfigurasi.pengaturan.produksi")

app = Celery("dokuvia")

# Seluruh pengaturan Celery diambil dari pengaturan Django dengan awalan CELERY_.
app.config_from_object("django.conf:settings", namespace="CELERY")

# Temukan tugas pada setiap aplikasi yang terdaftar.
app.autodiscover_tasks()


@app.task(bind=True, name="dokuvia.periksa_koneksi")
def periksa_koneksi(self) -> str:
    """Tugas sederhana untuk memastikan pekerja Celery merespons."""
    return f"ok dari {self.request.hostname}"
