"""
Pintu masuk WSGI untuk proyek Dokuvia.

Dipakai oleh Gunicorn pada lingkungan produksi.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "konfigurasi.pengaturan.produksi")

aplikasi_wsgi = get_wsgi_application()

# Nama standar yang dicari oleh server WSGI.
application = aplikasi_wsgi
