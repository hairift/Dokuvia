"""
Alat bantu bersama untuk pengujian Dokuvia.

Modul ini menyediakan fungsi untuk menjalankan alat pemrosesan secara nyata
melalui mesin pemrosesan, lalu membuka kembali berkas hasil untuk memastikan
isinya benar. Pemeriksaan kode status saja tidak cukup karena berkas hasil
bisa saja kosong atau rusak.
"""

from __future__ import annotations

import io
import zipfile
from datetime import timedelta
from pathlib import Path

from django.utils import timezone
from PIL import Image
from pypdf import PdfReader

from aplikasi.pemrosesan.mesin import jalankan_pekerjaan
from aplikasi.pemrosesan.models import (
    BerkasDokumen,
    PeranBerkas,
    PekerjaanPemrosesan,
)
from aplikasi.pemrosesan.penyimpanan import simpan_unggahan
from aplikasi.pemrosesan.registri import ambil_alat
from pengujian.berkas.pembuat import unggah


def jalankan_alat(
    kode: str,
    berkas: list[tuple[str, bytes]],
    parameter: dict | None = None,
    pengguna=None,
    kunci_tamu: str = "",
) -> PekerjaanPemrosesan:
    """
    Menjalankan satu alat dari awal sampai akhir melalui mesin pemrosesan.

    Parameter:
        kode: Kode alat pada registri.
        berkas: Daftar pasangan nama berkas dan isi byte.
        parameter: Parameter formulir yang sudah tervalidasi.
        pengguna: Pemilik pekerjaan, bila ada.
        kunci_tamu: Kunci tamu untuk pekerjaan tanpa pengguna.

    Hasil:
        Rekaman pekerjaan yang sudah diperbarui statusnya.
    """
    alat = ambil_alat(kode)
    if alat is None:
        raise AssertionError(f"Alat '{kode}' tidak terdaftar pada registri.")

    pekerjaan = PekerjaanPemrosesan.objects.create(
        pengguna=pengguna,
        kunci_tamu="" if pengguna else kunci_tamu,
        kode_alat=alat.kode,
        nama_alat=alat.nama,
        kategori_alat=alat.kategori,
        parameter=parameter or {},
        kedaluwarsa_pada=timezone.now() + timedelta(minutes=30),
        ukuran_masukan=sum(len(isi) for _, isi in berkas),
    )

    for urutan, (nama, isi) in enumerate(berkas):
        simpan_unggahan(unggah(nama, isi), pekerjaan, urutan=urutan)

    jalankan_pekerjaan(pekerjaan.id)
    pekerjaan.refresh_from_db()
    return pekerjaan


def keluaran(pekerjaan: PekerjaanPemrosesan) -> list[BerkasDokumen]:
    """Mengembalikan daftar berkas hasil milik sebuah pekerjaan."""
    return list(
        BerkasDokumen.objects.filter(pekerjaan=pekerjaan, peran=PeranBerkas.KELUARAN).order_by(
            "urutan"
        )
    )


def berkas_tunggal(pekerjaan: PekerjaanPemrosesan) -> BerkasDokumen:
    """Mengambil satu berkas hasil dan memastikan hanya ada satu."""
    daftar = keluaran(pekerjaan)
    if len(daftar) != 1:
        nama = [butir.nama_asli for butir in daftar]
        raise AssertionError(f"Diharapkan 1 berkas hasil, ditemukan {len(daftar)}: {nama}")
    return daftar[0]


def baca_pdf(berkas: BerkasDokumen) -> PdfReader:
    """Membuka berkas hasil sebagai PDF dan memastikan berkasnya ada."""
    jalur = berkas.jalur_lengkap
    if not Path(jalur).is_file():
        raise AssertionError(f"Berkas hasil tidak ditemukan di disk: {jalur}")
    return PdfReader(str(jalur))


def teks_pdf(berkas: BerkasDokumen) -> str:
    """Menggabungkan teks seluruh halaman sebuah berkas PDF hasil."""
    pembaca = baca_pdf(berkas)
    bagian: list[str] = []
    for halaman in pembaca.pages:
        try:
            bagian.append(halaman.extract_text() or "")
        except Exception:  # noqa: BLE001 - halaman rusak dianggap tanpa teks
            bagian.append("")
    return "\n".join(bagian)


def jumlah_halaman(berkas: BerkasDokumen) -> int:
    """Menghitung jumlah halaman sebuah berkas PDF hasil."""
    return len(baca_pdf(berkas).pages)


def baca_teks(berkas: BerkasDokumen) -> str:
    """Membaca berkas hasil sebagai teks UTF-8."""
    return Path(berkas.jalur_lengkap).read_text(encoding="utf-8", errors="replace")


def baca_zip(berkas: BerkasDokumen) -> zipfile.ZipFile:
    """Membuka berkas hasil sebagai arsip ZIP."""
    return zipfile.ZipFile(io.BytesIO(Path(berkas.jalur_lengkap).read_bytes()))


def buka_gambar(berkas: BerkasDokumen) -> Image.Image:
    """Membuka berkas hasil sebagai gambar dan memastikan dapat dibaca."""
    gambar = Image.open(berkas.jalur_lengkap)
    gambar.load()
    return gambar


def isi_media(berkas: BerkasDokumen) -> bytes:
    """Membaca isi biner sebuah berkas hasil."""
    return Path(berkas.jalur_lengkap).read_bytes()
