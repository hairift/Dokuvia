"""URL aplikasi alat PDF."""

from __future__ import annotations

from django.urls import path

from aplikasi.alat_pdf import views

app_name = "alat_pdf"

urlpatterns = [
    path("", views.katalog, name="katalog"),
    path("<slug:kode>/", views.detail_alat, name="detail"),
]
