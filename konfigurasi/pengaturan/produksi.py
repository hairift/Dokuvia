"""Pengaturan lingkungan produksi."""

from konfigurasi.pengaturan.basis import *  # noqa: F401,F403
from konfigurasi.pengaturan.basis import PENCATATAN, boolean, daftar, teks

DEBUG = False

ALLOWED_HOSTS = daftar("DJANGO_ALLOWED_HOSTS", ("localhost", "127.0.0.1"))

# Kunci wajib berasal dari variabel lingkungan pada produksi.
SECRET_KEY = teks("DJANGO_SECRET_KEY", wajib=True)

# Perlindungan transportasi.
#
# DOKUVIA_PAKSA_HTTPS menentukan apakah permintaan HTTP dialihkan ke HTTPS.
# Nilai bawaannya benar. Setel ke "false" hanya bila TLS dihentikan di depan
# proksi lain yang tidak meneruskan header X-Forwarded-Proto dengan benar,
# misalnya pada percobaan lokal memakai docker compose bawaan. Pada penyebaran
# nyata, biarkan nilai ini benar dan pastikan proksi mengirim
# X-Forwarded-Proto: https.
SECURE_SSL_REDIRECT = boolean("DOKUVIA_PAKSA_HTTPS", True)
SECURE_HSTS_SECONDS = 31536000 if SECURE_SSL_REDIRECT else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = SECURE_SSL_REDIRECT
SECURE_HSTS_PRELOAD = SECURE_SSL_REDIRECT
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

SESSION_COOKIE_SECURE = SECURE_SSL_REDIRECT
CSRF_COOKIE_SECURE = SECURE_SSL_REDIRECT
SESSION_COOKIE_HTTPONLY = True

# Penyimpanan statis terkompresi dan berversi.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# Surel produksi wajib memakai SMTP yang dikonfigurasi.
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

PENCATATAN["root"]["level"] = "WARNING"
PENCATATAN["loggers"]["dokuvia"]["level"] = "INFO"

# Tambahkan pencatatan ke berkas bila direktori log tersedia.
PENCATATAN["handlers"]["berkas"] = {
    "class": "logging.handlers.RotatingFileHandler",
    "filename": teks("DOKUVIA_BERKAS_LOG", "/var/log/dokuvia/dokuvia.log"),
    "maxBytes": 10 * 1024 * 1024,
    "backupCount": 5,
    "formatter": "ringkas",
}
PENCATATAN["loggers"]["dokuvia"]["handlers"] = ["konsol", "berkas"]
