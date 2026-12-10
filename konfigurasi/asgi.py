"""
Pintu masuk ASGI untuk proyek Dokuvia.

Dipakai bila aplikasi dijalankan melalui server ASGI.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "konfigurasi.pengaturan.produksi")

aplikasi_asgi = get_asgi_application()

application = aplikasi_asgi
