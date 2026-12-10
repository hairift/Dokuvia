"""URL aplikasi pembaca PDF."""

from __future__ import annotations

from django.urls import path

from aplikasi.pembaca_pdf import views

app_name = "pembaca"

urlpatterns = [
    path("<uuid:berkas_id>/", views.baca, name="baca"),
    path("<uuid:berkas_id>/halaman/<int:nomor>.png", views.gambar_halaman, name="gambar_halaman"),
    path("<uuid:berkas_id>/teks.json", views.teks_dokumen, name="teks_dokumen"),
    path("<uuid:berkas_id>/info.json", views.info_dokumen, name="info_dokumen"),
]
