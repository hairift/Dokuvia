"""
Tampilan penyunting PDF.

Editor bekerja dengan cara merender halaman sebagai gambar, menampilkan
lapisan interaktif di atasnya, lalu mengirim daftar suntingan ke server
untuk digambar ulang sebagai lapisan vektor pada dokumen baru.
"""

from __future__ import annotations

import json
import logging
import shutil
import uuid
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from aplikasi.pemrosesan.akses import ambil_berkas_berhak, kunci_tamu
from aplikasi.pemrosesan.antrean import kirim_ke_antrean
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.models import (
    BerkasDokumen,
    PekerjaanPemrosesan,
    PeranBerkas,
    StatusPekerjaan,
)
from aplikasi.riwayat.models import JenisAktivitas, RiwayatAktivitas

pencatat = logging.getLogger("dokuvia.penyunting")

JENIS_SUNTINGAN_SAH = {
    "teks",
    "catatan",
    "kotak",
    "elips",
    "garis",
    "sorot",
    "garis_bawah",
    "coret",
    "coretan",
    "gambar",
}


def sunting(request, berkas_id):
    """
    Menampilkan editor PDF.

    Parameter:
        berkas_id: ID berkas yang akan disunting.
    """
    berkas = ambil_berkas_berhak(request, berkas_id)

    if not berkas.nama_asli.lower().endswith(".pdf"):
        raise Http404("Hanya berkas PDF yang dapat disunting.")

    if not berkas.jalur_lengkap.is_file():
        raise Http404("Berkas fisik tidak ditemukan pada penyimpanan.")

    total = dasar.jumlah_halaman(berkas.jalur_lengkap)
    lebar_pt, tinggi_pt = dasar.ukuran_halaman_poin(berkas.jalur_lengkap, 0)

    konteks = {
        "berkas": berkas,
        "pekerjaan": berkas.pekerjaan,
        "jumlah_halaman": total,
        "lebar_poin": lebar_pt,
        "tinggi_poin": tinggi_pt,
        "judul_halaman": f"Sunting {berkas.nama_asli}",
        "deskripsi_meta": f"Sunting dokumen {berkas.nama_asli} langsung di Dokuvia.",
    }
    return render(request, "penyunting/sunting.html", konteks)


@require_POST
def terapkan(request, berkas_id):
    """
    Menerapkan suntingan editor dan membuat pekerjaan pemrosesan baru.

    Parameter:
        berkas_id: ID berkas sumber.
    """
    berkas_sumber = ambil_berkas_berhak(request, berkas_id)

    bahan = request.POST.get("suntingan", "[]")

    try:
        daftar = json.loads(bahan)
    except json.JSONDecodeError:
        return JsonResponse({"galat": "Data suntingan tidak dapat dibaca."}, status=400)

    if not isinstance(daftar, list) or not daftar:
        return JsonResponse(
            {"galat": "Belum ada suntingan. Tambahkan minimal satu elemen pada halaman."},
            status=400,
        )

    # Saring dan normalkan suntingan agar hanya jenis yang dikenal yang diproses.
    bersih: list[dict] = []
    for butir in daftar[:500]:
        if not isinstance(butir, dict):
            continue
        if butir.get("jenis") not in JENIS_SUNTINGAN_SAH:
            continue

        try:
            nomor = int(butir.get("halaman", 1))
        except (TypeError, ValueError):
            nomor = 1

        bersih.append(
            {
                "jenis": butir["jenis"],
                "halaman": max(1, nomor),
                "x": float(butir.get("x", 0) or 0),
                "y": float(butir.get("y", 0) or 0),
                "lebar": float(butir.get("lebar", 0) or 0),
                "tinggi": float(butir.get("tinggi", 0) or 0),
                "teks": str(butir.get("teks", ""))[:2000],
                "warna": str(butir.get("warna", "#111827"))[:9],
                "ukuran_font": float(butir.get("ukuran_font", 14) or 14),
                "opasitas": float(butir.get("opasitas", 1) or 1),
                "tebal": float(butir.get("tebal", 2) or 2),
                "titik": butir.get("titik", [])[:2000] if isinstance(butir.get("titik"), list) else [],
            }
        )

    if not bersih:
        return JsonResponse({"galat": "Tidak ada suntingan yang sah untuk diterapkan."}, status=400)

    pekerjaan = _buat_pekerjaan_suntingan(request, berkas_sumber, bersih)
    kirim_ke_antrean(pekerjaan)

    RiwayatAktivitas.catat(
        pengguna=request.user,
        kunci_tamu=kunci_tamu(request),
        jenis=JenisAktivitas.PEMROSESAN,
        kode_alat="sunting-langsung",
        nama_alat="Penyunting PDF",
        keterangan=f"Menerapkan {len(bersih)} suntingan",
        pekerjaan=pekerjaan,
        alamat_ip=request.META.get("REMOTE_ADDR"),
    )

    return JsonResponse(
        {
            "pekerjaan": str(pekerjaan.id),
            "jumlah_suntingan": len(bersih),
            "tautan": f"/pekerjaan/{pekerjaan.id}/",
        }
    )


def _buat_pekerjaan_suntingan(
    request, berkas_sumber: BerkasDokumen, suntingan: list[dict]
) -> PekerjaanPemrosesan:
    """
    Membuat pekerjaan baru dengan salinan berkas sumber sebagai masukan.

    Parameter:
        request: Permintaan HTTP.
        berkas_sumber: Berkas PDF yang disunting.
        suntingan: Daftar suntingan tervalidasi.

    Hasil:
        Rekaman pekerjaan yang siap dijalankan.
    """
    pengguna = request.user if request.user.is_authenticated else None
    masa_simpan = (
        settings.MASA_SIMPAN_HASIL_TERDAFTAR_MENIT
        if pengguna
        else settings.MASA_SIMPAN_DOKUMEN_MENIT
    )

    pekerjaan = PekerjaanPemrosesan.objects.create(
        pengguna=pengguna,
        kunci_tamu="" if pengguna else kunci_tamu(request),
        kode_alat="sunting-langsung",
        nama_alat="Penyunting PDF",
        kategori_alat="sunting",
        status=StatusPekerjaan.MENUNGGU,
        parameter={"suntingan": json.dumps(suntingan, ensure_ascii=False)},
        alamat_ip=request.META.get("REMOTE_ADDR"),
        kedaluwarsa_pada=timezone.now() + timedelta(minutes=masa_simpan),
        nama_keluaran="Dokumen tersunting",
    )

    subdirektori = timezone.now().strftime("%Y/%m")
    nama_simpanan = f"{uuid.uuid4().hex}.pdf"
    jalur_relatif = f"masukan/{subdirektori}/{nama_simpanan}"
    jalur_tujuan = Path(settings.MEDIA_ROOT) / jalur_relatif
    jalur_tujuan.parent.mkdir(parents=True, exist_ok=True)

    shutil.copy2(berkas_sumber.jalur_lengkap, jalur_tujuan)

    BerkasDokumen.objects.create(
        pekerjaan=pekerjaan,
        peran=PeranBerkas.MASUKAN,
        nama_asli=berkas_sumber.nama_asli,
        nama_simpanan=nama_simpanan,
        jalur_relatif=jalur_relatif,
        ukuran_byte=jalur_tujuan.stat().st_size,
        tipe_mime="application/pdf",
        hash_sha256=dasar.hitung_sidik_berkas(jalur_tujuan),
        jumlah_halaman=berkas_sumber.jumlah_halaman,
        urutan=0,
    )

    pekerjaan.jumlah_halaman_masukan = berkas_sumber.jumlah_halaman
    pekerjaan.ukuran_masukan = jalur_tujuan.stat().st_size
    pekerjaan.save(update_fields=["jumlah_halaman_masukan", "ukuran_masukan"])

    return pekerjaan
