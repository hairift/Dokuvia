"""Pemrosesan."""

from django.apps import AppConfig


class PemrosesanConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "aplikasi.pemrosesan"
    verbose_name = "Pemrosesan"
    label = "pemrosesan"

    def ready(self) -> None:
        """Memuat seluruh layanan alat agar registri layanan terisi."""
        from aplikasi.pemrosesan.layanan import muat_semua

        muat_semua()
