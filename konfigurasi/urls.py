"""
Konfigurasi URL utama proyek Dokuvia.
"""

from __future__ import annotations

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from aplikasi.inti.sitemap import SitemapStatis
from aplikasi.inti.views import (
    halaman_dokumentasi,
    halaman_dokumentasi_detail,
    halaman_lisensi,
    halaman_privasi,
    halaman_tentang,
    kesehatan_aplikasi,
    robots_txt,
)

admin.site.site_header = "Administrasi Dokuvia"
admin.site.site_title = "Dokuvia"
admin.site.index_title = "Panel kendali Dokuvia"

peta_situs = {"statis": SitemapStatis}

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    path("sitemap.xml", sitemap, {"sitemaps": peta_situs}, name="sitemap"),
    path("robots.txt", robots_txt, name="robots"),
    path("kesehatan/", kesehatan_aplikasi, name="kesehatan"),
    path("tentang/", halaman_tentang, name="tentang"),
    path("privasi/", halaman_privasi, name="privasi"),
    path("lisensi/", halaman_lisensi, name="lisensi"),
    path("dokumentasi/", halaman_dokumentasi, name="dokumentasi"),
    path("dokumentasi/<slug:nama>/", halaman_dokumentasi_detail, name="dokumentasi_detail"),
    path("", include("aplikasi.inti.urls")),
    path("", include("aplikasi.akun.urls")),
    path("dasbor/", include("aplikasi.dasbor.urls")),
    path("alat/", include("aplikasi.alat_pdf.urls")),
    path("pekerjaan/", include("aplikasi.pemrosesan.urls")),
    path("riwayat/", include("aplikasi.riwayat.urls")),
    path("ruang-kerja/", include("aplikasi.ruang_kerja.urls")),
    path("pembaca/", include("aplikasi.pembaca_pdf.urls")),
    path("penyunting/", include("aplikasi.penyunting_pdf.urls")),
]

# Berkas media dilayani langsung hanya pada mode pengembangan.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Penangan kesalahan khusus.
penangan_404 = "aplikasi.inti.views.galat_404"
penangan_500 = "aplikasi.inti.views.galat_500"
penangan_403 = "aplikasi.inti.views.galat_403"
penangan_429 = "aplikasi.inti.views.galat_429"
