"""URL aplikasi pemrosesan."""

from __future__ import annotations

from django.urls import path

from aplikasi.pemrosesan import views

app_name = "pemrosesan"

urlpatterns = [
    path("<uuid:pekerjaan_id>/", views.status_pekerjaan, name="status"),
    path("<uuid:pekerjaan_id>/status/", views.status_sebagian, name="status_sebagian"),
    path("<uuid:pekerjaan_id>/status.json", views.status_json, name="status_json"),
    path("<uuid:pekerjaan_id>/unduh/<uuid:berkas_id>/", views.unduh_berkas, name="unduh"),
    path("<uuid:pekerjaan_id>/hapus/", views.hapus_pekerjaan, name="hapus"),
    path("<uuid:pekerjaan_id>/batalkan/", views.batalkan_pekerjaan, name="batalkan"),
]
