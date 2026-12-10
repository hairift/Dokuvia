"""URL aplikasi inti: beranda, halaman publik, dan utilitas."""

from __future__ import annotations

from django.urls import path

from aplikasi.inti import views

app_name = "inti"

urlpatterns = [
    path("", views.beranda, name="beranda"),
    path("ganti-tema/", views.ganti_tema, name="ganti_tema"),
    path("ganti-bahasa/", views.ganti_bahasa, name="ganti_bahasa"),
    path("kesehatan/ringkas/", views.kesehatan_ringkas, name="kesehatan_ringkas"),
]
