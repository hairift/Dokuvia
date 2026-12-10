"""Pengaturan lingkungan pengembangan lokal."""

from konfigurasi.pengaturan.basis import *  # noqa: F401,F403
from konfigurasi.pengaturan.basis import AKAR_PROYEK, PENCATATAN, boolean

DEBUG = True

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]", "0.0.0.0", "testserver"]

# Pada pengembangan, surel ditampilkan di konsol agar tautan atur ulang sandi
# dapat diperiksa tanpa konfigurasi SMTP.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Berkas statis dilayani langsung oleh server pengembangan.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

# Muat ulang templat pada setiap permintaan agar perubahan langsung terlihat
# tanpa perlu memulai ulang server pengembangan. Django membungkus pemuat
# templat dengan cached.Loader secara bawaan, sehingga daftar pemuat perlu
# ditulis eksplisit. Bila loaders didefinisikan, APP_DIRS harus dimatikan.
TEMPLATES[0]["OPTIONS"]["debug"] = True
TEMPLATES[0]["APP_DIRS"] = False
TEMPLATES[0]["OPTIONS"]["loaders"] = [
    "django.template.loaders.filesystem.Loader",
    "django.template.loaders.app_directories.Loader",
]

# Kunci pengembangan yang tetap agar sesi tidak terputus saat server dimulai ulang.
SECRET_KEY = "kunci-pengembangan-lokal-dokuvia-hanya-untuk-mesin-pengembang"

INTERNAL_IPS = ["127.0.0.1", "localhost"]

# Matikan pembatas laju saat pengembangan bila diinginkan lewat variabel lingkungan.
if boolean("DOKUVIA_MATIKAN_PEMBATAS_LAJU", False):
    PEMBATAS_LAJU = {}

PENCATATAN["root"]["level"] = "INFO"
PENCATATAN["loggers"]["dokuvia"]["level"] = "DEBUG"
