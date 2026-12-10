"""
Pengaturan dasar proyek Dokuvia.

Berkas ini memuat konfigurasi yang berlaku untuk semua lingkungan.
Pengaturan khusus lingkungan pengembangan, pengujian, dan produksi
diwarisi dari berkas ini.
"""

from __future__ import annotations

from pathlib import Path

from konfigurasi.lingkungan import (
    boolean,
    daftar,
    muat_berkas_env,
    angka,
    teks,
)

# ---------------------------------------------------------------------------
# Lokasi dasar proyek
# ---------------------------------------------------------------------------

AKAR_PROYEK = Path(__file__).resolve().parent.parent.parent

# Muat berkas .env bila tersedia. Nilai dari lingkungan sistem tetap diutamakan.
muat_berkas_env(AKAR_PROYEK / ".env")

# ---------------------------------------------------------------------------
# Identitas produk
# ---------------------------------------------------------------------------

DOKUVIA_NAMA = "Dokuvia"
DOKUVIA_TAGLINE = "Every Document. One Workspace."
DOKUVIA_DESKRIPSI = (
    "Dokuvia adalah ruang kerja dokumen terpadu untuk mengelola, menyunting, "
    "mengonversi, dan memproses berkas PDF secara aman."
)
DOKUVIA_PEMILIK_HAK_CIPTA = "Muhammad Arif Triyana"
DOKUVIA_ALAMAT_REPOSITORI = "https://github.com/hairift/Dokuvia"
DOKUVIA_VERSI = "1.0.0"
DOKUVIA_LISENSI = "AGPL-3.0"

# ---------------------------------------------------------------------------
# Kunci keamanan dan mode kerja
# ---------------------------------------------------------------------------

SECRET_KEY = teks(
    "DJANGO_SECRET_KEY",
    "kunci-pengembangan-dokuvia-jangan-dipakai-di-produksi-9f2b7c4e",
)

DEBUG = boolean("DJANGO_DEBUG", False)

MODE_PENGUJIAN = False

# ---------------------------------------------------------------------------
# Aplikasi
# ---------------------------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "django.contrib.sitemaps",
    # Aplikasi internal Dokuvia.
    "aplikasi.inti",
    "aplikasi.akun",
    "aplikasi.pemrosesan",
    "aplikasi.alat_pdf",
    "aplikasi.penyunting_pdf",
    "aplikasi.pembaca_pdf",
    "aplikasi.ruang_kerja",
    "aplikasi.riwayat",
    "aplikasi.notifikasi",
    "aplikasi.dasbor",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django.middleware.gzip.GZipMiddleware",
    # Middleware internal Dokuvia.
    "aplikasi.inti.middleware.PenjagaSesiTamu",
    "aplikasi.inti.middleware.PembatasLajuPermintaan",
    "aplikasi.inti.middleware.KebijakanKeamananKonten",
]

ROOT_URLCONF = "konfigurasi.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [AKAR_PROYEK / "templat"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "django.template.context_processors.i18n",
                "aplikasi.inti.konteks.pengaturan_umum",
                "aplikasi.inti.konteks.identitas_tampilan",
                "aplikasi.notifikasi.konteks.notifikasi_belum_dibaca",
            ],
            "builtins": [
                "aplikasi.inti.templatetag",
            ],
        },
    },
]

WSGI_APPLICATION = "konfigurasi.wsgi.application"
ASGI_APPLICATION = "konfigurasi.asgi.application"

# ---------------------------------------------------------------------------
# Basis data
# ---------------------------------------------------------------------------

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": teks("POSTGRES_DB", "dokuvia"),
        "USER": teks("POSTGRES_USER", "postgres"),
        "PASSWORD": teks("POSTGRES_PASSWORD", ""),
        "HOST": teks("POSTGRES_HOST", "localhost"),
        "PORT": teks("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": angka("POSTGRES_CONN_MAX_AGE", 60),
        "OPTIONS": {
            "connect_timeout": 10,
        },
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# Autentikasi
# ---------------------------------------------------------------------------

AUTH_USER_MODEL = "akun.Pengguna"

AUTHENTICATION_BACKENDS = [
    "aplikasi.akun.backend.BackendSurelAtauNamaPengguna",
]

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
        "OPTIONS": {"user_attributes": ("nama_lengkap", "email", "nama_pengguna")},
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 10},
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
    {
        "NAME": "aplikasi.akun.validator.ValidatorKekuatanSandi",
    },
]

# Parameter hashing sandi yang kuat dan tetap ringan untuk perangkat biasa.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.ScryptPasswordHasher",
]

LOGIN_URL = "akun:masuk"
LOGIN_REDIRECT_URL = "dasbor:beranda"
LOGOUT_REDIRECT_URL = "inti:beranda"

# Lama sesi aktif.
SESSION_COOKIE_AGE = 60 * 60 * 24 * 14
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_SAVE_EVERY_REQUEST = True
SESSION_ENGINE = "django.contrib.sessions.backends.db"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_TRUSTED_ORIGINS = daftar(
    "DJANGO_CSRF_TRUSTED_ORIGINS",
    ("http://localhost:8000", "http://127.0.0.1:8000"),
)

# ---------------------------------------------------------------------------
# Internasionalisasi
# ---------------------------------------------------------------------------

LANGUAGE_CODE = "id"
LANGUAGE_COOKIE_NAME = "dokuvia_bahasa"
LANGUAGE_COOKIE_AGE = 60 * 60 * 24 * 365

TIME_ZONE = teks("DOKUVIA_ZONA_WAKTU", "Asia/Jakarta")
USE_I18N = True
USE_TZ = True

LANGUAGES = [
    ("id", "Bahasa Indonesia"),
    ("en", "English"),
]

LOCALE_PATHS = [AKAR_PROYEK / "locale"]

# ---------------------------------------------------------------------------
# Berkas statis dan media
# ---------------------------------------------------------------------------

STATIC_URL = "static/"
STATIC_ROOT = AKAR_PROYEK / "aset_terkumpul"
STATICFILES_DIRS = [AKAR_PROYEK / "aset_statis"]

MEDIA_URL = "media/"
MEDIA_ROOT = Path(teks("DOKUVIA_MEDIA_ROOT", str(AKAR_PROYEK / "media")))

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# ---------------------------------------------------------------------------
# Konfigurasi dokumen dan pemrosesan
# ---------------------------------------------------------------------------

# Batas ukuran satu berkas unggahan dalam byte (bawaan 50 MB).
BATAS_UKURAN_BERKAS = angka("DOKUVIA_BATAS_UKURAN_BERKAS", 50 * 1024 * 1024)

# Batas jumlah berkas dalam satu pekerjaan.
BATAS_JUMLAH_BERKAS = angka("DOKUVIA_BATAS_JUMLAH_BERKAS", 30)

# Batas total ukuran seluruh berkas dalam satu pekerjaan.
BATAS_TOTAL_UNGGAHAN = angka("DOKUVIA_BATAS_TOTAL_UNGGAHAN", 200 * 1024 * 1024)

# Batas jumlah halaman yang diproses per pekerjaan.
BATAS_JUMLAH_HALAMAN = angka("DOKUVIA_BATAS_JUMLAH_HALAMAN", 2000)

# Masa simpan dokumen sementara dalam menit (bawaan 120 menit).
MASA_SIMPAN_DOKUMEN_MENIT = angka("DOKUVIA_MASA_SIMPAN_MENIT", 120)

# Masa simpan hasil untuk pengguna terdaftar dalam menit (bawaan 7 hari).
MASA_SIMPAN_HASIL_TERDAFTAR_MENIT = angka("DOKUVIA_MASA_SIMPAN_TERDAFTAR_MENIT", 60 * 24 * 7)

# Batas waktu satu pekerjaan pemrosesan dalam detik.
BATAS_WAKTU_PEMROSESAN = angka("DOKUVIA_BATAS_WAKTU_PEMROSESAN", 300)

# Mode antrean pemrosesan: "sebaris" menjalankan pekerjaan di proses yang sama,
# "seleri" mengirim pekerjaan ke pekerja Celery.
MODE_ANTREAN = teks("DOKUVIA_MODE_ANTREAN", "sebaris")

# Jumlah pekerja paralel pada mode antrean sebaris.
JUMLAH_PEKERJA_SEBARIS = angka("DOKUVIA_JUMLAH_PEKERJA_SEBARIS", 4)

# Lokasi biner pendukung. Kosongkan untuk deteksi otomatis.
LOKASI_LIBREOFFICE = teks("DOKUVIA_LOKASI_LIBREOFFICE", "")
LOKASI_TESSERACT = teks("DOKUVIA_LOKASI_TESSERACT", "")

# Bahasa OCR yang diaktifkan.
BAHASA_OCR = daftar("DOKUVIA_BAHASA_OCR", ("ind", "eng"))

# Resolusi render pratinjau halaman dalam DPI.
DPI_PRATINJAU = angka("DOKUVIA_DPI_PRATINJAU", 110)

# Batas laju permintaan: jumlah permintaan per jendela waktu (detik).
PEMBATAS_LAJU = {
    "unggah": (angka("DOKUVIA_LAJU_UNGGAH", 30), 60),
    "masuk": (angka("DOKUVIA_LAJU_MASUK", 12), 300),
    "daftar": (angka("DOKUVIA_LAJU_DAFTAR", 6), 900),
    "lupa_sandi": (angka("DOKUVIA_LAJU_LUPA_SANDI", 5), 900),
    "umum": (angka("DOKUVIA_LAJU_UMUM", 240), 60),
}

# ---------------------------------------------------------------------------
# Surel
# ---------------------------------------------------------------------------

EMAIL_BACKEND = teks(
    "DJANGO_EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)
EMAIL_HOST = teks("DJANGO_EMAIL_HOST", "")
EMAIL_PORT = angka("DJANGO_EMAIL_PORT", 587)
EMAIL_HOST_USER = teks("DJANGO_EMAIL_USER", "")
EMAIL_HOST_PASSWORD = teks("DJANGO_EMAIL_PASSWORD", "")
EMAIL_USE_TLS = boolean("DJANGO_EMAIL_USE_TLS", True)
EMAIL_USE_SSL = boolean("DJANGO_EMAIL_USE_SSL", False)
EMAIL_TIMEOUT = angka("DJANGO_EMAIL_TIMEOUT", 15)
DEFAULT_FROM_EMAIL = teks("DJANGO_DEFAULT_FROM_EMAIL", "Dokuvia <no-reply@dokuvia.app>")
SERVER_EMAIL = DEFAULT_FROM_EMAIL

# Masa berlaku tautan atur ulang sandi dalam detik (bawaan 1 jam).
MASA_BERLAKU_ATUR_ULANG_SANDI = angka("DOKUVIA_MASA_ATUR_ULANG_SANDI", 3600)

# Masa berlaku token verifikasi surel dalam detik (bawaan 3 hari).
MASA_BERLAKU_VERIFIKASI_SUREL = angka("DOKUVIA_MASA_VERIFIKASI_SUREL", 60 * 60 * 72)

# ---------------------------------------------------------------------------
# Celery
# ---------------------------------------------------------------------------

REDIS_URL = teks("DOKUVIA_REDIS_URL", "redis://localhost:6379/0")

CELERY_BROKER_URL = teks("DOKUVIA_CELERY_BROKER", REDIS_URL)
CELERY_RESULT_BACKEND = teks("DOKUVIA_CELERY_BACKEND", REDIS_URL)
CELERY_TASK_ALWAYS_EAGER = False
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TIME_LIMIT = BATAS_WAKTU_PEMROSESAN + 60
CELERY_TASK_SOFT_TIME_LIMIT = BATAS_WAKTU_PEMROSESAN
CELERY_WORKER_MAX_TASKS_PER_CHILD = 40
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True

CELERY_BEAT_SCHEDULE = {
    "bersihkan-dokumen-kedaluwarsa": {
        "task": "aplikasi.pemrosesan.tugas.bersihkan_dokumen_kedaluwarsa",
        "schedule": 300.0,
    },
    "perbarui-status-pekerjaan-macet": {
        "task": "aplikasi.pemrosesan.tugas.tandai_pekerjaan_macet",
        "schedule": 600.0,
    },
}

# ---------------------------------------------------------------------------
# Keamanan
# ---------------------------------------------------------------------------

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "SAMEORIGIN"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"

# Kebijakan keamanan konten dasar. Nilai dapat diperluas pada lingkungan produksi.
KEBIJAKAN_KEAMANAN_KONTEN = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "font-src 'self' data:; "
    "connect-src 'self'; "
    "frame-ancestors 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

PENCATATAN = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "ringkas": {"format": "[{asctime}] {levelname} {name}: {message}", "style": "{"},
    },
    "handlers": {
        "konsol": {
            "class": "logging.StreamHandler",
            "formatter": "ringkas",
        },
    },
    "root": {"handlers": ["konsol"], "level": "INFO"},
    "loggers": {
        "django.request": {"handlers": ["konsol"], "level": "WARNING", "propagate": False},
        "dokuvia": {"handlers": ["konsol"], "level": "INFO", "propagate": False},
    },
}

# ---------------------------------------------------------------------------
# Pesan dan tampilan
# ---------------------------------------------------------------------------

MESSAGE_STORAGE = "django.contrib.messages.storage.session.SessionStorage"

# Cache dipakai untuk pembatas laju dan data ringan lainnya.
CACHES = {
    "default": {
        "BACKEND": teks("DOKUVIA_CACHE_BACKEND", "django.core.cache.backends.locmem.LocMemCache"),
        "LOCATION": teks("DOKUVIA_CACHE_LOKASI", "dokuvia-cache"),
        "TIMEOUT": 300,
    }
}

# Bila Redis tersedia, cache dapat dipakai bersama antar proses.
if boolean("DOKUVIA_GUNAKAN_REDIS_CACHE", False):
    CACHES["default"] = {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
    }

# Batas unggahan pada tingkat server aplikasi (dipakai oleh pemeriksaan middleware).
DATA_UPLOAD_MAX_MEMORY_SIZE = 8 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 8 * 1024 * 1024
DATA_UPLOAD_MAX_NUMBER_FILES = BATAS_JUMLAH_BERKAS + 5
