"""
Tampilan aplikasi inti.

Mencakup beranda publik, halaman informasi, penampil dokumentasi,
pemeriksaan kesehatan aplikasi, dan penanganan galat.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from django.conf import settings
from django.db import connection
from django.db.models import Count, Sum
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import translation
from django.views.decorators.http import require_POST

from aplikasi.pemrosesan.models import PekerjaanPemrosesan, StatusPekerjaan
from aplikasi.pemrosesan.registri import (
    KATEGORI_ALAT,
    URUTAN_KATEGORI,
    alat_per_kategori,
    alat_unggulan,
    periksa_kelengkapan,
    semua_alat,
)

pencatat = logging.getLogger("dokuvia.inti")

# Berkas dokumentasi yang boleh ditampilkan melalui penampil dokumentasi.
DOKUMEN_PUBLIK = {
    "README": "Ikhtisar Proyek",
    "PANDUAN_INSTALASI": "Panduan Instalasi",
    "PANDUAN_PENGEMBANGAN": "Panduan Pengembangan",
    "ARSITEKTUR_SISTEM": "Arsitektur Sistem",
    "STRUKTUR_PROYEK": "Struktur Proyek",
    "DOKUMENTASI_BASIS_DATA": "Dokumentasi Basis Data",
    "DOKUMENTASI_API": "Dokumentasi API",
    "DOKUMENTASI_KEAMANAN": "Dokumentasi Keamanan",
    "KEBIJAKAN_PRIVASI": "Kebijakan Privasi",
    "PANDUAN_PENGGUNA": "Panduan Pengguna",
    "PANDUAN_ADMINISTRATOR": "Panduan Administrator",
    "PANDUAN_DEPLOYMENT": "Panduan Deployment",
    "PANDUAN_PENGUJIAN": "Panduan Pengujian",
    "PANDUAN_KONTRIBUSI": "Panduan Kontribusi",
    "DAFTAR_FITUR": "Daftar Fitur",
    "CHANGELOG": "Catatan Perubahan",
    "MATRIKS_KELENGKAPAN_FITUR": "Matriks Kelengkapan Fitur",
}


def _statistik_publik() -> dict:
    """
    Menghitung statistik nyata dari basis data.

    Hasil:
        Kamus berisi jumlah pekerjaan selesai, jumlah halaman diproses,
        dan jumlah pengguna terdaftar.
    """
    try:
        selesai = PekerjaanPemrosesan.objects.filter(status=StatusPekerjaan.SELESAI)
        agregat = selesai.aggregate(
            jumlah=Count("id"),
            halaman=Sum("jumlah_halaman_keluaran"),
            ukuran=Sum("ukuran_keluaran"),
        )

        from django.contrib.auth import get_user_model

        jumlah_pengguna = get_user_model().objects.filter(is_active=True).count()

        return {
            "dokumen_selesai": agregat["jumlah"] or 0,
            "halaman_diproses": agregat["halaman"] or 0,
            "byte_diproses": agregat["ukuran"] or 0,
            "pengguna_terdaftar": jumlah_pengguna,
            "jumlah_alat": len(semua_alat()),
        }
    except Exception:  # noqa: BLE001 - migrasi mungkin belum dijalankan
        return {
            "dokumen_selesai": 0,
            "halaman_diproses": 0,
            "byte_diproses": 0,
            "pengguna_terdaftar": 0,
            "jumlah_alat": len(semua_alat()),
        }


def beranda(request):
    """Menampilkan halaman beranda publik Dokuvia."""
    kelompok = alat_per_kategori()

    kategori_ringkas = [
        {
            "kode": kode,
            "nama": KATEGORI_ALAT[kode]["nama"],
            "ringkasan": KATEGORI_ALAT[kode]["ringkasan"],
            "ikon": KATEGORI_ALAT[kode]["ikon"],
            "jumlah": len(kelompok.get(kode, [])),
        }
        for kode in URUTAN_KATEGORI
    ]

    konteks = {
        "alat_unggulan": alat_unggulan()[:8],
        "kategori_ringkas": kategori_ringkas,
        "statistik": _statistik_publik(),
        "judul_halaman": "Ruang kerja dokumen terpadu",
        "deskripsi_meta": (
            "Dokuvia menyatukan pengelolaan, penyuntingan, konversi, dan pengamanan PDF "
            "dalam satu ruang kerja yang cepat, aman, dan terbuka."
        ),
    }

    return render(request, "inti/beranda.html", konteks)


def halaman_tentang(request):
    """Menampilkan halaman tentang Dokuvia."""
    return render(
        request,
        "inti/tentang.html",
        {
            "judul_halaman": "Tentang Dokuvia",
            "deskripsi_meta": (
                "Dokuvia adalah platform produktivitas dokumen sumber terbuka yang dibangun "
                "dengan Django dan Python."
            ),
            "statistik": _statistik_publik(),
            "jumlah_alat": len(semua_alat()),
            "kategori": KATEGORI_ALAT,
        },
    )


def halaman_privasi(request):
    """Menampilkan kebijakan privasi aplikasi."""
    return render(
        request,
        "inti/privasi.html",
        {
            "judul_halaman": "Kebijakan Privasi",
            "deskripsi_meta": "Bagaimana Dokuvia menangani berkas dan data pengguna.",
            "masa_simpan_menit": settings.MASA_SIMPAN_DOKUMEN_MENIT,
            "masa_simpan_terdaftar_jam": settings.MASA_SIMPAN_HASIL_TERDAFTAR_MENIT // 60,
            "batas_mb": settings.BATAS_UKURAN_BERKAS // (1024 * 1024),
        },
    )


def halaman_lisensi(request):
    """Menampilkan informasi lisensi perangkat lunak."""
    isi_lisensi = ""
    jalur_lisensi = Path(settings.AKAR_PROYEK) / "LICENSE"

    if jalur_lisensi.is_file():
        isi_lisensi = jalur_lisensi.read_text(encoding="utf-8", errors="replace")

    return render(
        request,
        "inti/lisensi.html",
        {
            "judul_halaman": "Lisensi",
            "deskripsi_meta": "Dokuvia dirilis di bawah lisensi GNU AGPL versi 3.0.",
            "isi_lisensi": isi_lisensi,
        },
    )


def halaman_dokumentasi(request):
    """Menampilkan daftar dokumentasi proyek."""
    daftar = [
        {
            "slug": slug.lower().replace("_", "-"),
            "berkas": slug,
            "judul": judul,
            "ada": (Path(settings.AKAR_PROYEK) / "dokumentasi" / f"{slug}.md").is_file(),
        }
        for slug, judul in DOKUMEN_PUBLIK.items()
    ]

    return render(
        request,
        "inti/dokumentasi.html",
        {
            "judul_halaman": "Dokumentasi",
            "deskripsi_meta": "Dokumentasi lengkap Dokuvia dalam bahasa Indonesia.",
            "daftar_dokumen": daftar,
        },
    )


def halaman_dokumentasi_detail(request, nama: str):
    """
    Menampilkan isi satu berkas dokumentasi.

    Parameter:
        nama: Slug dokumen, misalnya "panduan-instalasi".
    """
    import markdown

    slug = nama.upper().replace("-", "_")
    if slug not in DOKUMEN_PUBLIK:
        raise Http404("Dokumen tidak ditemukan.")

    jalur = Path(settings.AKAR_PROYEK) / "dokumentasi" / f"{slug}.md"
    if not jalur.is_file():
        raise Http404("Berkas dokumentasi belum tersedia.")

    isi_markdown = jalur.read_text(encoding="utf-8", errors="replace")
    isi_html = markdown.markdown(
        isi_markdown,
        extensions=["extra", "sane_lists", "toc", "tables", "fenced_code"],
    )

    return render(
        request,
        "inti/dokumentasi_detail.html",
        {
            "judul_halaman": DOKUMEN_PUBLIK[slug],
            "deskripsi_meta": f"Dokumentasi Dokuvia: {DOKUMEN_PUBLIK[slug]}.",
            "isi_dokumen": isi_html,
            "nama_dokumen": DOKUMEN_PUBLIK[slug],
            "slug_aktif": nama,
            "daftar_dokumen": [
                {"slug": kunci.lower().replace("_", "-"), "judul": judul}
                for kunci, judul in DOKUMEN_PUBLIK.items()
            ],
        },
    )


def kesehatan_aplikasi(request):
    """
    Memeriksa kesehatan aplikasi dan dependensinya.

    Hasil berupa JSON yang dapat dipakai pemantauan otomatis.
    """
    from aplikasi.pemrosesan.layanan.konversi_masuk import mesin_konversi_tersedia
    from aplikasi.pemrosesan.layanan.ocr import mesin_ocr_tersedia
    from aplikasi.pemrosesan.registri import periksa_kelengkapan

    pemeriksaan: dict = {"status": "sehat", "pemeriksaan": {}}

    # Basis data.
    try:
        with connection.cursor() as kursor:
            kursor.execute("SELECT 1")
            kursor.fetchone()
        pemeriksaan["pemeriksaan"]["basis_data"] = {"status": "sehat"}
    except Exception as galat:  # noqa: BLE001
        pemeriksaan["status"] = "bermasalah"
        pemeriksaan["pemeriksaan"]["basis_data"] = {
            "status": "bermasalah",
            "keterangan": type(galat).__name__,
        }

    # Penyimpanan media.
    try:
        akar_media = Path(settings.MEDIA_ROOT)
        akar_media.mkdir(parents=True, exist_ok=True)
        uji = akar_media / ".uji-tulis"
        uji.write_text("ok", encoding="utf-8")
        uji.unlink()
        pemeriksaan["pemeriksaan"]["penyimpanan"] = {"status": "sehat"}
    except Exception as galat:  # noqa: BLE001
        pemeriksaan["status"] = "bermasalah"
        pemeriksaan["pemeriksaan"]["penyimpanan"] = {
            "status": "bermasalah",
            "keterangan": type(galat).__name__,
        }

    # Mesin pendukung.
    pemeriksaan["pemeriksaan"]["mesin_konversi"] = {
        "status": "tersedia" if mesin_konversi_tersedia() else "tidak_tersedia",
        "keterangan": "LibreOffice untuk konversi dokumen kantor.",
    }
    pemeriksaan["pemeriksaan"]["mesin_ocr"] = {
        "status": "tersedia" if mesin_ocr_tersedia() else "tidak_tersedia",
        "keterangan": "Tesseract untuk pengenalan teks.",
    }

    kelengkapan = periksa_kelengkapan()
    pemeriksaan["pemeriksaan"]["registri_alat"] = {
        "status": "lengkap" if not kelengkapan["alat_tanpa_layanan"] else "tidak_lengkap",
        "jumlah_alat": len(semua_alat()),
        "alat_tanpa_layanan": kelengkapan["alat_tanpa_layanan"],
        "layanan_tanpa_alat": kelengkapan["layanan_tanpa_alat"],
    }

    pemeriksaan["pemeriksaan"]["antrean"] = {"mode": settings.MODE_ANTREAN}

    kode_status = 200 if pemeriksaan["status"] == "sehat" else 503
    return JsonResponse(pemeriksaan, status=kode_status)


def kesehatan_ringkas(request):
    """Menampilkan ringkasan status sistem untuk halaman internal."""
    from aplikasi.pemrosesan.layanan.konversi_masuk import mesin_konversi_tersedia
    from aplikasi.pemrosesan.layanan.ocr import (
        bahasa_tersedia,
        mesin_ocr_tersedia,
    )

    data = {
        "konversi": mesin_konversi_tersedia(),
        "ocr": mesin_ocr_tersedia(),
        "bahasa_ocr": bahasa_tersedia(),
        "mode_antrean": settings.MODE_ANTREAN,
    }
    return JsonResponse(data)


@require_POST
def ganti_tema(request):
    """
    Menyimpan preferensi tema pengguna.

    Tema disimpan pada sesi dan pada profil bila pengguna sudah masuk.
    """
    tema = request.POST.get("tema", "sistem")
    if tema not in {"terang", "gelap", "sistem"}:
        tema = "sistem"

    request.session["tema"] = tema

    if request.user.is_authenticated:
        request.user.tema = tema
        request.user.save(update_fields=["tema"])

    tujuan = request.POST.get("berikutnya") or request.META.get("HTTP_REFERER") or reverse("inti:beranda")
    return redirect(tujuan)


@require_POST
def ganti_bahasa(request):
    """
    Mengubah bahasa antarmuka aplikasi.

    Parameter:
        bahasa: Kode bahasa tujuan, "id" atau "en".
    """
    bahasa = request.POST.get("bahasa", "id")
    if bahasa not in {"id", "en"}:
        bahasa = "id"

    translation.activate(bahasa)
    request.session["django_language"] = bahasa

    if request.user.is_authenticated:
        request.user.bahasa = bahasa
        request.user.save(update_fields=["bahasa"])

    tujuan = request.POST.get("berikutnya") or request.META.get("HTTP_REFERER") or reverse("inti:beranda")
    balasan = redirect(tujuan)
    balasan.set_cookie(settings.LANGUAGE_COOKIE_NAME, bahasa, max_age=settings.LANGUAGE_COOKIE_AGE)
    return balasan


# ---------------------------------------------------------------------------
# Berkas untuk mesin pencari
# ---------------------------------------------------------------------------


def robots_txt(request):
    """
    Menyajikan berkas robots.txt secara dinamis.

    Halaman pribadi seperti dasbor, riwayat, dan hasil pemrosesan tidak
    diizinkan untuk diindeks.
    """
    baris = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /dasbor/",
        "Disallow: /riwayat/",
        "Disallow: /ruang-kerja/",
        "Disallow: /pekerjaan/",
        "Disallow: /pengaturan/",
        "Disallow: /masuk/",
        "Disallow: /daftar/",
        "Disallow: /lupa-sandi/",
        "Disallow: /admin/",
        "Disallow: /media/",
        "",
        f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}",
        "",
    ]
    return HttpResponse("\n".join(baris), content_type="text/plain; charset=utf-8")


# ---------------------------------------------------------------------------
# Penangan galat
# ---------------------------------------------------------------------------


def galat_404(request, exception=None):
    """Menampilkan halaman 404 yang ramah."""
    return render(request, "kesalahan/404.html", {"judul_halaman": "Halaman tidak ditemukan"}, status=404)


def galat_500(request):
    """Menampilkan halaman 500 tanpa membocorkan detail internal."""
    return render(
        request,
        "kesalahan/500.html",
        {"judul_halaman": "Terjadi kesalahan pada server"},
        status=500,
    )


def galat_403(request, exception=None):
    """Menampilkan halaman 403."""
    return render(request, "kesalahan/403.html", {"judul_halaman": "Akses ditolak"}, status=403)


def galat_429(request, exception=None):
    """Menampilkan halaman 429 ketika batas permintaan terlampaui."""
    return render(
        request,
        "kesalahan/429.html",
        {"judul_halaman": "Terlalu banyak permintaan"},
        status=429,
    )
