#!/usr/bin/env python
"""
Berkas pengelola utama proyek Dokuvia.

Menjalankan perintah administratif Django, misalnya:
    python manage.py runserver
    python manage.py migrate
    python manage.py test
"""

import os
import sys
from pathlib import Path


def utama() -> None:
    """Menjalankan perintah administratif Django."""
    # Perintah pengujian selalu memakai pengaturan khusus pengujian, karena
    # pengaturan itu menjalankan pemrosesan secara langsung, mematikan pembatas
    # laju, dan memakai direktori media terpisah. Tanpa ini, pengujian akan
    # berjalan asinkron dan hasilnya tidak deterministik.
    if len(sys.argv) > 1 and sys.argv[1] in {"test", "pytest"}:
        os.environ["DJANGO_SETTINGS_MODULE"] = "konfigurasi.pengaturan.pengujian"
    else:
        # Tentukan modul pengaturan bawaan bila belum ditentukan lewat variabel lingkungan.
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "konfigurasi.pengaturan.pengembangan")

    try:
        from django.core.management import execute_from_command_line
    except ImportError as galat:
        raise ImportError(
            "Django tidak dapat diimpor. Pastikan lingkungan virtual sudah aktif "
            "dan dependensi telah dipasang melalui pip install -r persyaratan.txt."
        ) from galat

    # Tambahkan akar proyek ke jalur pencarian modul.
    akar_proyek = Path(__file__).resolve().parent
    sys.path.insert(0, str(akar_proyek))

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    utama()
