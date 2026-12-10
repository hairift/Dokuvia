"""
Tampilan pembaca PDF.

Menyediakan halaman pembaca, penyedia gambar halaman, pencarian teks,
dan informasi dokumen.
"""

from __future__ import annotations

import json
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from aplikasi.pemrosesan.akses import ambil_berkas_berhak
from aplikasi.pemrosesan.layanan import dasar


def _direktori_pratinjau(berkas_id) -> Path:
    """Mengembalikan direktori cache pratinjau untuk sebuah berkas."""
    direktori = Path(settings.MEDIA_ROOT) / "pratinjau" / str(berkas_id)
    direktori.mkdir(parents=True, exist_ok=True)
    return direktori


def _jalur_pratinjau(berkas, nomor: int, dpi: int) -> Path:
    """Menyusun jalur berkas pratinjau halaman."""
    return _direktori_pratinjau(berkas.id) / f"halaman-{nomor:04d}-{dpi}.png"


def baca(request, berkas_id):
    """
    Menampilkan antarmuka pembaca PDF.

    Parameter:
        berkas_id: ID berkas yang akan dibaca.
    """
    berkas = ambil_berkas_berhak(request, berkas_id)

    if not berkas.nama_asli.lower().endswith(".pdf"):
        raise Http404("Berkas ini bukan dokumen PDF.")

    if not berkas.jalur_lengkap.is_file():
        raise Http404("Berkas fisik tidak ditemukan pada penyimpanan.")

    total = dasar.jumlah_halaman(berkas.jalur_lengkap)

    konteks = {
        "berkas": berkas,
        "pekerjaan": berkas.pekerjaan,
        "jumlah_halaman": total,
        "judul_halaman": berkas.nama_asli,
        "deskripsi_meta": f"Baca {berkas.nama_asli} langsung di Dokuvia.",
    }
    return render(request, "pembaca/baca.html", konteks)


@require_GET
def gambar_halaman(request, berkas_id, nomor: int):
    """
    Mengirim gambar satu halaman dalam bentuk PNG.

    Hasil render disimpan pada cache agar pembacaan berulang tidak
    memakan waktu.
    """
    berkas = ambil_berkas_berhak(request, berkas_id)

    try:
        dpi = int(request.GET.get("dpi", settings.DPI_PRATINJAU))
    except (TypeError, ValueError):
        dpi = settings.DPI_PRATINJAU

    dpi = max(48, min(240, dpi))

    if not berkas.jalur_lengkap.is_file():
        raise Http404("Berkas fisik tidak ditemukan.")

    total = dasar.jumlah_halaman(berkas.jalur_lengkap)

    if nomor < 1 or nomor > total:
        raise Http404("Halaman tidak ditemukan.")

    jalur_cache = _jalur_pratinjau(berkas, nomor, dpi)

    if not jalur_cache.is_file():
        gambar = dasar.render_halaman(berkas.jalur_lengkap, nomor - 1, dpi=dpi)
        jalur_cache.write_bytes(dasar.gambar_ke_bytes(gambar, "png").getvalue())

    balasan = FileResponse(jalur_cache.open("rb"), content_type="image/png")
    balasan["Cache-Control"] = "private, max-age=3600"
    return balasan


@require_GET
def teks_dokumen(request, berkas_id):
    """
    Mengirim teks setiap halaman dalam bentuk JSON untuk fitur pencarian.

    Parameter:
        berkas_id: ID berkas dokumen.
    """
    berkas = ambil_berkas_berhak(request, berkas_id)

    if not berkas.jalur_lengkap.is_file():
        raise Http404("Berkas fisik tidak ditemukan.")

    try:
        daftar_teks = dasar.teks_seluruh_halaman(berkas.jalur_lengkap)
    except Exception:  # noqa: BLE001
        daftar_teks = []

    return JsonResponse(
        {
            "berkas": berkas.nama_asli,
            "halaman": [
                {"nomor": nomor, "teks": dasar.normalisasi_teks(teks)}
                for nomor, teks in enumerate(daftar_teks, start=1)
            ],
        }
    )


@require_GET
def info_dokumen(request, berkas_id):
    """Mengirim informasi teknis dokumen dalam bentuk JSON."""
    berkas = ambil_berkas_berhak(request, berkas_id)

    if not berkas.jalur_lengkap.is_file():
        raise Http404("Berkas fisik tidak ditemukan.")

    pembaca = dasar.buka_pdf(berkas.jalur_lengkap, izinkan_terkunci=True)

    metadata = {}
    try:
        mentah = pembaca.metadata or {}
        metadata = {
            "judul": str(mentah.get("/Title", "") or ""),
            "penulis": str(mentah.get("/Author", "") or ""),
            "subjek": str(mentah.get("/Subject", "") or ""),
            "pembuat": str(mentah.get("/Creator", "") or ""),
            "produsen": str(mentah.get("/Producer", "") or ""),
        }
    except Exception:  # noqa: BLE001
        metadata = {}

    halaman_pertama = pembaca.pages[0]
    lebar = float(halaman_pertama.mediabox.width)
    tinggi = float(halaman_pertama.mediabox.height)

    return JsonResponse(
        {
            "nama": berkas.nama_asli,
            "jumlah_halaman": len(pembaca.pages),
            "ukuran_byte": berkas.ukuran_byte,
            "terenkripsi": pembaca.is_encrypted,
            "lebar_poin": round(lebar, 2),
            "tinggi_poin": round(tinggi, 2),
            "orientasi": "lanskap" if lebar > tinggi else "potret",
            "metadata": metadata,
        }
    )
