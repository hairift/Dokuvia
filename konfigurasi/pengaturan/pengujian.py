"""Pengaturan lingkungan pengujian otomatis."""

from konfigurasi.pengaturan.basis import *  # noqa: F401,F403
from konfigurasi.pengaturan.basis import AKAR_PROYEK, PENCATATAN

DEBUG = False
MODE_PENGUJIAN = True

SECRET_KEY = "kunci-pengujian-dokuvia-tidak-digunakan-di-produksi"

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]

# Pengujian memakai basis data sementara yang dibuat Django.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "dokuvia",
        "USER": "postgres",
        "PASSWORD": "",
        "HOST": "localhost",
        "PORT": "5432",
        "TEST": {"NAME": "uji_dokuvia"},
    }
}

# Jalankan pemrosesan secara langsung agar hasil pengujian deterministik.
MODE_ANTREAN = "langsung"

# Kenali berkas pengujian berbahasa Indonesia dengan awalan uji_.
TEST_RUNNER = "pengujian.penjalan.PenjalanUji"

# Matikan pembatas laju agar pengujian tidak saling memengaruhi.
PEMBATAS_LAJU = {}

# Gunakan penyimpanan berkas sementara di dalam direktori pengujian.
MEDIA_ROOT = AKAR_PROYEK / "media_uji"

# Surel ditampung di memori untuk diperiksa oleh pengujian.
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Hashing sandi cepat khusus pengujian.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

PENCATATAN["root"]["level"] = "ERROR"
