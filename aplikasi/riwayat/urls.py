"""URL aplikasi riwayat."""

from __future__ import annotations

from django.urls import path

from aplikasi.riwayat import views

app_name = "riwayat"

urlpatterns = [
    path("", views.daftar, name="daftar"),
    path("aktivitas/", views.aktivitas, name="aktivitas"),
]
