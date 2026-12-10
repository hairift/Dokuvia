"""Pembaca PDF."""

from django.apps import AppConfig


class PembacaPdfConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "aplikasi.pembaca_pdf"
    verbose_name = "Pembaca PDF"
    label = "pembaca_pdf"
