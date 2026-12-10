"""URL aplikasi ruang kerja."""

from __future__ import annotations

from django.urls import path

from aplikasi.ruang_kerja import views

app_name = "ruang_kerja"

urlpatterns = [
    path("", views.daftar, name="daftar"),
    path("simpan/<uuid:berkas_id>/", views.simpan, name="simpan"),
    path("<uuid:dokumen_id>/buka/", views.buka, name="buka"),
    path("<uuid:dokumen_id>/hapus/", views.hapus, name="hapus"),
    path("<uuid:dokumen_id>/favorit/", views.ubah_favorit, name="favorit"),
]
