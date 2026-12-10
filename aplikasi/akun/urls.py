"""URL aplikasi akun."""

from __future__ import annotations

from django.urls import path

from aplikasi.akun import views

app_name = "akun"

urlpatterns = [
    path("masuk/", views.masuk, name="masuk"),
    path("daftar/", views.daftar, name="daftar"),
    path("keluar/", views.keluar, name="keluar"),
    path("lupa-sandi/", views.lupa_sandi, name="lupa_sandi"),
    path("atur-ulang-sandi/<str:token>/", views.atur_ulang_sandi, name="atur_ulang_sandi"),
    path("verifikasi-surel/<str:token>/", views.verifikasi_surel, name="verifikasi_surel"),
    path("verifikasi-surel/kirim-ulang/", views.kirim_ulang_verifikasi, name="kirim_ulang_verifikasi"),
    path("pengaturan/profil/", views.pengaturan_profil, name="pengaturan_profil"),
    path("pengaturan/sandi/", views.pengaturan_sandi, name="pengaturan_sandi"),
    path("pengaturan/tampilan/", views.pengaturan_tampilan, name="pengaturan_tampilan"),
    path("pengaturan/keamanan/", views.pengaturan_keamanan, name="pengaturan_keamanan"),
    path("pengaturan/privasi/", views.pengaturan_privasi, name="pengaturan_privasi"),
    path("pengaturan/keamanan/sesi/<int:sesi_id>/cabut/", views.cabut_sesi, name="cabut_sesi"),
    path("pengaturan/privasi/hapus-akun/", views.hapus_akun, name="hapus_akun"),
]
