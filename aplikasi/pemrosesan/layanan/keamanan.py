"""
Layanan keamanan dokumen.

Mencakup penguncian dengan sandi, pembukaan kunci, enkripsi AES,
pengaturan izin akses, dan verifikasi integritas berkas.

Sandi dokumen tidak pernah dicatat pada log maupun disimpan di basis data.
"""

from __future__ import annotations

import json
from pathlib import Path

from django.utils import timezone
from pypdf import PdfWriter
from pypdf.constants import UserAccessPermissions

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.registri import daftarkan_layanan


def _izin_akses(cetak: bool, salin: bool, ubah: bool, anotasi: bool = True) -> int:
    """
    Menyusun nilai izin akses PDF dari pilihan pengguna.

    Parameter:
        cetak: Mengizinkan pencetakan.
        salin: Mengizinkan penyalinan teks dan grafik.
        ubah: Mengizinkan penyuntingan isi.
        anotasi: Mengizinkan penambahan anotasi.

    Hasil:
        Nilai bitmask izin akses.
    """
    izin = UserAccessPermissions(0)

    if cetak:
        izin |= UserAccessPermissions.PRINT
        izin |= UserAccessPermissions.PRINT_TO_REPRESENTATION
    if salin:
        izin |= UserAccessPermissions.EXTRACT
        izin |= UserAccessPermissions.EXTRACT_TEXT_AND_GRAPHICS
    if ubah:
        izin |= UserAccessPermissions.MODIFY
        izin |= UserAccessPermissions.ADD_OR_MODIFY
    if anotasi:
        izin |= UserAccessPermissions.ADD_OR_MODIFY
        izin |= UserAccessPermissions.FILL_FORM_FIELDS

    return int(izin)


def _validasi_sandi(sandi: str) -> str:
    """Memastikan sandi memenuhi panjang minimum."""
    sandi = (sandi or "").strip()
    if len(sandi) < 6:
        raise GalatPemrosesan("Sandi dokumen minimal 6 karakter.")
    if len(sandi) > 128:
        raise GalatPemrosesan("Sandi dokumen maksimal 128 karakter.")
    return sandi


def _simpan(konteks: KonteksPemrosesan, penulis: PdfWriter, akhiran: str) -> None:
    """Menyimpan hasil dan mendaftarkannya sebagai berkas keluaran."""
    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    tujuan = konteks.direktori_keluaran / f"{akar}-{akhiran}.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    total = dasar.verifikasi_pdf(tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=total)


@daftarkan_layanan("kunci-pdf")
def kunci_pdf(konteks: KonteksPemrosesan) -> None:
    """
    Melindungi dokumen dengan sandi.

    Parameter formulir:
        sandi: Sandi untuk membuka dokumen.
        sandi_pemilik: Sandi pemilik untuk mengubah izin.
        izin_cetak, izin_salin, izin_ubah: Izin akses.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur, izinkan_terkunci=True)

    if pembaca.is_encrypted:
        raise GalatPemrosesan("Dokumen ini sudah terkunci. Gunakan alat Buka Kunci PDF.")

    sandi = _validasi_sandi(konteks.ambil_teks("sandi"))
    sandi_pemilik = konteks.ambil_teks("sandi_pemilik") or sandi

    penulis = PdfWriter()
    for halaman in pembaca.pages:
        penulis.add_page(halaman)

    penulis.encrypt(
        user_password=sandi,
        owner_password=sandi_pemilik,
        permissions_flag=_izin_akses(
            konteks.ambil_boolean("izin_cetak", True),
            konteks.ambil_boolean("izin_salin", False),
            konteks.ambil_boolean("izin_ubah", False),
        ),
        algorithm="AES-256",
    )

    konteks.laporkan(90, "Menerapkan perlindungan sandi")
    _simpan(konteks, penulis, "terkunci")


@daftarkan_layanan("buka-kunci-pdf")
def buka_kunci_pdf(konteks: KonteksPemrosesan) -> None:
    """
    Menghapus sandi dari dokumen.

    Parameter formulir:
        sandi: Sandi dokumen saat ini.
    """
    jalur = konteks.masukan()
    sandi = konteks.ambil_teks("sandi")

    pembaca = dasar.buka_pdf_terbuka(jalur, sandi)

    penulis = PdfWriter()
    for halaman in pembaca.pages:
        penulis.add_page(halaman)

    konteks.laporkan(90, "Menghapus perlindungan sandi")
    _simpan(konteks, penulis, "tanpa-kunci")


@daftarkan_layanan("enkripsi-pdf")
def enkripsi_pdf(konteks: KonteksPemrosesan) -> None:
    """
    Menerapkan enkripsi dengan pilihan algoritme.

    Parameter formulir:
        sandi, algoritme, izin_cetak, izin_salin, izin_ubah.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur, izinkan_terkunci=True)

    if pembaca.is_encrypted:
        raise GalatPemrosesan("Dokumen sudah terenkripsi. Buka kuncinya terlebih dahulu.")

    sandi = _validasi_sandi(konteks.ambil_teks("sandi"))
    algoritme = konteks.ambil_pilihan("algoritme", "aes256")
    algoritme_pypdf = "AES-256" if algoritme == "aes256" else "AES-128"

    penulis = PdfWriter()
    for halaman in pembaca.pages:
        penulis.add_page(halaman)

    penulis.encrypt(
        user_password=sandi,
        owner_password=sandi,
        permissions_flag=_izin_akses(
            konteks.ambil_boolean("izin_cetak", True),
            konteks.ambil_boolean("izin_salin", False),
            konteks.ambil_boolean("izin_ubah", False),
        ),
        algorithm=algoritme_pypdf,
    )

    konteks.laporkan(90, f"Menerapkan enkripsi {algoritme_pypdf}")
    _simpan(konteks, penulis, f"terenkripsi-{algoritme}")


@daftarkan_layanan("atur-izin-pdf")
def atur_izin_pdf(konteks: KonteksPemrosesan) -> None:
    """
    Mengubah izin akses dokumen menggunakan sandi pemilik.

    Dokumen hasil dapat dibuka tanpa sandi, tetapi tindakan tertentu
    dibatasi sesuai izin yang dipilih.

    Parameter formulir:
        sandi_pemilik, izin_cetak, izin_salin, izin_ubah, izin_anotasi.
    """
    jalur = konteks.masukan()
    sandi_pemilik = _validasi_sandi(konteks.ambil_teks("sandi_pemilik"))

    pembaca = dasar.buka_pdf_terbuka(jalur, sandi_pemilik)

    penulis = PdfWriter()
    for halaman in pembaca.pages:
        penulis.add_page(halaman)

    penulis.encrypt(
        user_password="",
        owner_password=sandi_pemilik,
        permissions_flag=_izin_akses(
            konteks.ambil_boolean("izin_cetak", True),
            konteks.ambil_boolean("izin_salin", True),
            konteks.ambil_boolean("izin_ubah", False),
            konteks.ambil_boolean("izin_anotasi", True),
        ),
        algorithm="AES-256",
    )

    konteks.laporkan(90, "Menerapkan izin akses baru")
    _simpan(konteks, penulis, "izin-baru")


@daftarkan_layanan("verifikasi-integritas")
def verifikasi_integritas(konteks: KonteksPemrosesan) -> None:
    """
    Memeriksa keutuhan struktur dokumen dan menghitung sidik digital.

    Hasil berupa laporan teks berisi sidik SHA-256, ukuran berkas,
    jumlah halaman, serta temuan pemeriksaan struktur.
    """
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]

    sidik = dasar.hitung_sidik_berkas(jalur)
    ukuran = Path(jalur).stat().st_size

    temuan: list[dict] = []
    jumlah_halaman = 0
    terenkripsi = False

    try:
        pembaca = dasar.buka_pdf(jalur, izinkan_terkunci=True)
        terenkripsi = pembaca.is_encrypted
        jumlah_halaman = len(pembaca.pages)
        temuan.append(
            {"nama": "Struktur dokumen", "status": "lulus", "keterangan": "Berkas dapat dibuka sebagai PDF."}
        )
    except GalatPemrosesan as galat:
        temuan.append({"nama": "Struktur dokumen", "status": "gagal", "keterangan": str(galat)})

    if jumlah_halaman > 0:
        rusak = 0
        for indeks in range(jumlah_halaman):
            try:
                _ = pembaca.pages[indeks].mediabox
            except Exception:  # noqa: BLE001
                rusak += 1

        temuan.append(
            {
                "nama": "Keterbacaan halaman",
                "status": "lulus" if rusak == 0 else "peringatan",
                "keterangan": (
                    f"Seluruh {jumlah_halaman} halaman dapat dibaca."
                    if rusak == 0
                    else f"{rusak} dari {jumlah_halaman} halaman bermasalah."
                ),
            }
        )

    temuan.append(
        {
            "nama": "Enkripsi",
            "status": "informasi",
            "keterangan": "Dokumen terenkripsi." if terenkripsi else "Dokumen tidak terenkripsi.",
        }
    )

    laporan = {
        "nama_berkas": berkas.nama_asli,
        "ukuran_byte": ukuran,
        "ukuran_terbaca": dasar.format_ukuran(ukuran),
        "sidik_sha256": sidik,
        "jumlah_halaman": jumlah_halaman,
        "terenkripsi": terenkripsi,
        "waktu_pemeriksaan": timezone.now().isoformat(),
        "temuan": temuan,
    }

    tujuan = konteks.direktori_keluaran / f"{Path(berkas.nama_asli).stem}-integritas.json"
    tujuan.write_text(json.dumps(laporan, ensure_ascii=False, indent=2), encoding="utf-8")
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, tipe_mime="application/json")

    konteks.laporkan(96, f"Sidik SHA-256: {sidik[:16]}...")
