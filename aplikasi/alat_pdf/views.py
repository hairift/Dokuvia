"""
Tampilan katalog alat dan formulir pemrosesan.
"""

from __future__ import annotations

import logging

from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from aplikasi.alat_pdf.models import KonfigurasiAlat
from aplikasi.pemrosesan.antrean import kirim_ke_antrean
from aplikasi.pemrosesan.konteks import GalatPemrosesan
from aplikasi.pemrosesan.models import (
    PekerjaanPemrosesan,
    StatusPekerjaan,
)
from aplikasi.pemrosesan.penyimpanan import simpan_unggahan, validasi_kumpulan
from aplikasi.pemrosesan.registri import (
    KATEGORI_ALAT,
    URUTAN_KATEGORI,
    Alat,
    Parameter,
    alat_per_kategori,
    ambil_alat,
    cari_alat,
    semua_alat,
)
from aplikasi.riwayat.models import JenisAktivitas, RiwayatAktivitas

pencatat = logging.getLogger("dokuvia.alat")

# Alat yang membutuhkan kanvas gambar pada formulir.
ALAT_DENGAN_KANVAS = {"gambar-bebas"}

# Alat yang menerima berkas pendamping.
ALAT_DENGAN_PENDAMPING = {"tambah-gambar", "tanda-tangan-pdf"}


def _alamat_klien(request) -> str | None:
    """Mengambil alamat IP klien."""
    diteruskan = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if diteruskan:
        return diteruskan.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def katalog(request):
    """Menampilkan seluruh katalog alat dengan pencarian dan penyaringan."""
    kata_kunci = (request.GET.get("cari") or "").strip()
    kategori_aktif = (request.GET.get("kategori") or "").strip()

    if kata_kunci:
        daftar = cari_alat(kata_kunci)
    else:
        daftar = semua_alat()

    if kategori_aktif in KATEGORI_ALAT:
        daftar = [alat for alat in daftar if alat.kategori == kategori_aktif]

    kelompok = {kode: [] for kode in URUTAN_KATEGORI}
    for alat in daftar:
        kelompok.setdefault(alat.kategori, []).append(alat)

    konteks = {
        "kelompok_alat": kelompok,
        "kategori_alat": KATEGORI_ALAT,
        "urutan_kategori": URUTAN_KATEGORI,
        "kata_kunci": kata_kunci,
        "kategori_aktif": kategori_aktif,
        "jumlah_hasil": len(daftar),
        "judul_halaman": "Katalog alat",
        "deskripsi_meta": (
            "Jelajahi seluruh alat Dokuvia untuk mengatur halaman, mengonversi, menyunting, "
            "mengompres, mengamankan, dan mengenali teks dokumen PDF."
        ),
    }
    return render(request, "alat/katalog.html", konteks)


def _kumpulkan_parameter(alat: Alat, data) -> tuple[dict, list[str]]:
    """
    Membaca dan memvalidasi parameter formulir alat.

    Parameter:
        alat: Definisi alat.
        data: Data POST dari permintaan.

    Hasil:
        Pasangan kamus parameter tervalidasi dan daftar galat.
    """
    hasil: dict = {}
    galat: list[str] = []

    for parameter in alat.parameter:
        nilai_mentah = data.get(parameter.nama)

        if parameter.jenis == "boolean":
            hasil[parameter.nama] = nilai_mentah in {"on", "1", "true", "ya"}
            continue

        nilai_mentah = (nilai_mentah or "").strip()

        if parameter.wajib and not nilai_mentah:
            galat.append(f"{parameter.label} wajib diisi.")
            continue

        if parameter.jenis == "angka":
            if not nilai_mentah:
                hasil[parameter.nama] = parameter.nilai_bawaan()
                continue

            try:
                angka = float(nilai_mentah.replace(",", "."))
            except ValueError:
                galat.append(f"{parameter.label} harus berupa angka.")
                continue

            if parameter.minimum is not None and angka < parameter.minimum:
                galat.append(f"{parameter.label} minimal {parameter.minimum:g}.")
                continue
            if parameter.maksimum is not None and angka > parameter.maksimum:
                galat.append(f"{parameter.label} maksimal {parameter.maksimum:g}.")
                continue

            hasil[parameter.nama] = int(angka) if angka == int(angka) else angka
            continue

        if parameter.jenis == "pilihan":
            pilihan_sah = {kunci for kunci, _ in parameter.pilihan}
            if nilai_mentah and nilai_mentah not in pilihan_sah:
                galat.append(f"{parameter.label} berisi pilihan yang tidak dikenal.")
                continue
            hasil[parameter.nama] = nilai_mentah or parameter.bawaan
            continue

        hasil[parameter.nama] = nilai_mentah if nilai_mentah else parameter.nilai_bawaan()

    return hasil, galat


@require_http_methods(["GET", "POST"])
def detail_alat(request, kode: str):
    """
    Menampilkan formulir alat dan memproses unggahan berkas.

    Parameter:
        kode: Kode alat dari katalog.
    """
    alat = ambil_alat(kode)

    if alat is None:
        raise Http404("Alat tidak ditemukan.")

    if not KonfigurasiAlat.alat_aktif(kode):
        messages.warning(
            request,
            "Alat ini sedang dinonaktifkan oleh administrator. Silakan pilih alat lain.",
        )
        return redirect("alat_pdf:katalog")

    galat_formulir: list[str] = []

    if request.method == "POST":
        berkas_unggahan = request.FILES.getlist("berkas")
        parameter, galat_parameter = _kumpulkan_parameter(alat, request.POST)
        galat_formulir.extend(galat_parameter)

        if not berkas_unggahan:
            galat_formulir.append("Unggah minimal satu berkas untuk diproses.")

        if not galat_formulir:
            try:
                validasi_kumpulan(berkas_unggahan, alat)
            except GalatPemrosesan as galat:
                galat_formulir.append(str(galat))

        if not galat_formulir:
            try:
                pekerjaan = _buat_pekerjaan(request, alat, parameter, berkas_unggahan)
            except GalatPemrosesan as galat:
                galat_formulir.append(str(galat))
            else:
                mode = kirim_ke_antrean(pekerjaan)

                RiwayatAktivitas.catat(
                    pengguna=request.user,
                    kunci_tamu=getattr(request, "kunci_tamu", ""),
                    jenis=JenisAktivitas.PEMROSESAN,
                    kode_alat=alat.kode,
                    nama_alat=alat.nama,
                    keterangan=f"Memulai {alat.nama}",
                    pekerjaan=pekerjaan,
                    alamat_ip=_alamat_klien(request),
                )

                pencatat.info(
                    "Pekerjaan %s (%s) dikirim melalui mode %s.",
                    pekerjaan.id,
                    alat.kode,
                    mode,
                )
                return redirect("pemrosesan:status", pekerjaan_id=pekerjaan.id)

    konteks = {
        "alat": alat,
        "galat_formulir": galat_formulir,
        "kategori_alat": KATEGORI_ALAT,
        "pakai_kanvas": alat.kode in ALAT_DENGAN_KANVAS,
        "pakai_pendamping": alat.kode in ALAT_DENGAN_PENDAMPING,
        "judul_halaman": alat.nama,
        "deskripsi_meta": f"{alat.nama}: {alat.ringkasan}",
        "alat_terkait": [
            butir
            for butir in semua_alat()
            if butir.kategori == alat.kategori and butir.kode != alat.kode
        ][:5],
    }
    return render(request, "alat/detail.html", konteks)


def _buat_pekerjaan(
    request, alat: Alat, parameter: dict, berkas_unggahan: list
) -> PekerjaanPemrosesan:
    """
    Membuat rekaman pekerjaan dan menyimpan seluruh berkas masukan.

    Parameter:
        request: Permintaan HTTP.
        alat: Alat yang akan dijalankan.
        parameter: Parameter tervalidasi.
        berkas_unggahan: Daftar berkas yang diunggah.

    Hasil:
        Rekaman pekerjaan yang sudah siap diproses.
    """
    from datetime import timedelta

    from django.utils import timezone

    pengguna = request.user if request.user.is_authenticated else None
    kunci_tamu = "" if pengguna else getattr(request, "kunci_tamu", "")

    masa_simpan = (
        settings.MASA_SIMPAN_HASIL_TERDAFTAR_MENIT
        if pengguna
        else settings.MASA_SIMPAN_DOKUMEN_MENIT
    )

    with transaction.atomic():
        pekerjaan = PekerjaanPemrosesan.objects.create(
            pengguna=pengguna,
            kunci_tamu=kunci_tamu,
            kode_alat=alat.kode,
            nama_alat=alat.nama,
            kategori_alat=alat.kategori,
            status=StatusPekerjaan.MENUNGGU,
            parameter=parameter,
            alamat_ip=_alamat_klien(request),
            kedaluwarsa_pada=timezone.now() + timedelta(minutes=masa_simpan),
        )

        total_halaman = 0

        for urutan, berkas in enumerate(berkas_unggahan):
            dokumen = simpan_unggahan(berkas, pekerjaan, urutan=urutan)
            total_halaman += dokumen.jumlah_halaman

        if total_halaman > settings.BATAS_JUMLAH_HALAMAN:
            raise GalatPemrosesan(
                f"Dokumen memiliki total {total_halaman} halaman, melebihi batas "
                f"{settings.BATAS_JUMLAH_HALAMAN} halaman per pekerjaan."
            )

        pekerjaan.jumlah_halaman_masukan = total_halaman
        pekerjaan.ukuran_masukan = sum(
            berkas.ukuran_byte for berkas in pekerjaan.berkas.all()
        )
        pekerjaan.nama_keluaran = alat.nama
        pekerjaan.save(
            update_fields=["jumlah_halaman_masukan", "ukuran_masukan", "nama_keluaran"]
        )

    return pekerjaan
