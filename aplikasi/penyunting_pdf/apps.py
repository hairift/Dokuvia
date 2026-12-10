"""Penyunting PDF."""

from django.apps import AppConfig


class PenyuntingPdfConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "aplikasi.penyunting_pdf"
    verbose_name = "Penyunting PDF"
    label = "penyunting_pdf"
