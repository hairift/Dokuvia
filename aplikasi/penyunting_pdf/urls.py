"""URL aplikasi penyunting PDF."""

from __future__ import annotations

from django.urls import path

from aplikasi.penyunting_pdf import views

app_name = "penyunting"

urlpatterns = [
    path("<uuid:berkas_id>/", views.sunting, name="sunting"),
    path("<uuid:berkas_id>/terapkan/", views.terapkan, name="terapkan"),
]
