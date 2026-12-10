"""URL aplikasi dasbor."""

from __future__ import annotations

from django.urls import path

from aplikasi.dasbor import views

app_name = "dasbor"

urlpatterns = [
    path("", views.beranda, name="beranda"),
    path("statistik.json", views.statistik, name="statistik"),
]
