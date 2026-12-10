"""Alat PDF."""

from django.apps import AppConfig


class AlatPdfConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "aplikasi.alat_pdf"
    verbose_name = "Alat PDF"
    label = "alat_pdf"

    def ready(self) -> None:
        """Memuat katalog alat agar registri terisi saat aplikasi siap."""
        from aplikasi.alat_pdf import katalog  # noqa: F401
