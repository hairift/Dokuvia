"""
Pemroses konteks templat.

Menyediakan data yang dibutuhkan hampir seluruh halaman, seperti nama
aplikasi, versi, dan preferensi tampilan pengguna.
"""

from __future__ import annotations

from django.conf import settings


def pengaturan_umum(request) -> dict:
    """Menyediakan identitas produk dan pengaturan umum aplikasi."""
    return {
        "NAMA_APLIKASI": settings.DOKUVIA_NAMA,
        "TAGLINE_APLIKASI": settings.DOKUVIA_TAGLINE,
        "DESKRIPSI_APLIKASI": settings.DOKUVIA_DESKRIPSI,
        "VERSI_APLIKASI": settings.DOKUVIA_VERSI,
        "LISENSI_APLIKASI": settings.DOKUVIA_LISENSI,
        "ALAMAT_REPOSITORI": settings.DOKUVIA_ALAMAT_REPOSITORI,
        "PEMILIK_HAK_CIPTA": settings.DOKUVIA_PEMILIK_HAK_CIPTA,
        "BATAS_UKURAN_MB": settings.BATAS_UKURAN_BERKAS // (1024 * 1024),
        "BATAS_JUMLAH_BERKAS": settings.BATAS_JUMLAH_BERKAS,
        "MASA_SIMPAN_MENIT": settings.MASA_SIMPAN_DOKUMEN_MENIT,
        "TAHUN_SEKARANG": __import__("django.utils.timezone", fromlist=["now"]).now().year,
    }


def identitas_tampilan(request) -> dict:
    """
    Menyediakan preferensi tema dan bahasa pengguna.

    Nilai diambil dari profil pengguna bila tersedia, lalu dari sesi,
    lalu dari nilai bawaan.
    """
    tema = request.session.get("tema", "sistem")
    bahasa = request.session.get("django_language", settings.LANGUAGE_CODE)

    pengguna = getattr(request, "user", None)
    if pengguna is not None and pengguna.is_authenticated:
        tema = getattr(pengguna, "tema", tema) or tema
        bahasa = getattr(pengguna, "bahasa", bahasa) or bahasa

    if tema not in {"terang", "gelap", "sistem"}:
        tema = "sistem"

    return {
        "tema_aktif": tema,
        "bahasa_aktif": bahasa,
        "kunci_tamu": getattr(request, "kunci_tamu", ""),
    }
