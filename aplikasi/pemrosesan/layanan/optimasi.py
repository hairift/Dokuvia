"""
Layanan kompresi dan optimasi dokumen.

Semua angka pengurangan ukuran berasal dari berkas nyata sebelum dan
sesudah pemrosesan. Tidak ada statistik yang dikarang.
"""

from __future__ import annotations

import io
import logging
from pathlib import Path

from PIL import Image
from pypdf import PdfReader, PdfWriter

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.registri import daftarkan_layanan

pencatat = logging.getLogger("dokuvia.pemrosesan")

# Batas piksel gambar agar hasil tetap wajar pada layar dan cetak.
PROFIL_KOMPRESI = {
    "ringan": {"dpi": 220, "kualitas": 85, "kompres_isi": True},
    "seimbang": {"dpi": 150, "kualitas": 72, "kompres_isi": True},
    "kuat": {"dpi": 110, "kualitas": 55, "kompres_isi": True},
}


def _optimalkan_gambar_halaman(
    halaman, dpi_maks: int, kualitas: int, lebar_pt: float, tinggi_pt: float
) -> int:
    """
    Mengompres ulang gambar yang tertanam pada satu halaman.

    Parameter:
        halaman: Halaman PDF yang diproses.
        dpi_maks: Resolusi maksimum gambar dalam DPI.
        kualitas: Kualitas JPEG.
        lebar_pt: Lebar halaman dalam poin.
        tinggi_pt: Tinggi halaman dalam poin.

    Hasil:
        Jumlah gambar yang berhasil dioptimalkan.
    """
    batas_piksel = int(max(lebar_pt, tinggi_pt) / 72 * max(72, dpi_maks))
    jumlah = 0

    try:
        daftar_gambar = list(halaman.images)
    except Exception:  # noqa: BLE001 - sebagian berkas memiliki gambar rusak
        return 0

    for gambar_berkas in daftar_gambar:
        try:
            citra = gambar_berkas.image
            if citra is None:
                continue

            if citra.mode in {"RGBA", "LA", "P"}:
                latar = Image.new("RGB", citra.size, (255, 255, 255))
                citra_rgba = citra.convert("RGBA")
                latar.paste(citra_rgba, mask=citra_rgba.split()[-1])
                citra = latar
            elif citra.mode != "RGB":
                citra = citra.convert("RGB")

            sisi_terbesar = max(citra.width, citra.height)
            if sisi_terbesar > batas_piksel:
                rasio = batas_piksel / sisi_terbesar
                ukuran_baru = (max(1, int(citra.width * rasio)), max(1, int(citra.height * rasio)))
                citra = citra.resize(ukuran_baru, Image.LANCZOS)

            penampung = io.BytesIO()
            citra.save(penampung, format="JPEG", quality=kualitas, optimize=True, progressive=True)
            penampung.seek(0)

            gambar_baru = Image.open(penampung)
            gambar_baru.load()
            gambar_berkas.replace(gambar_baru)
            jumlah += 1
        except Exception as galat:  # noqa: BLE001 - lewati gambar yang tidak dapat diproses
            # Kegagalan satu gambar tidak boleh menggagalkan seluruh dokumen,
            # tetapi tetap dicatat agar masalah tidak tersembunyi.
            pencatat.warning("Gambar dilewati saat optimasi: %s", galat)
            continue

    return jumlah


def _tulis_dan_laporkan(konteks: KonteksPemrosesan, penulis: PdfWriter, akhiran: str) -> None:
    """Menyimpan hasil sekaligus melaporkan perbandingan ukuran nyata."""
    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    tujuan = konteks.direktori_keluaran / f"{akar}-{akhiran}.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    total = dasar.verifikasi_pdf(tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=total)

    ukuran_awal = konteks.berkas_masukan[0].ukuran_byte
    ukuran_akhir = Path(tujuan).stat().st_size

    if ukuran_akhir >= ukuran_awal:
        konteks.laporkan(
            96,
            f"Ukuran akhir {dasar.format_ukuran(ukuran_akhir)}. "
            "Dokumen ini sudah optimal sehingga ukurannya tidak mengecil.",
        )
    else:
        selisih = (ukuran_awal - ukuran_akhir) / ukuran_awal * 100
        konteks.laporkan(
            96,
            f"Ukuran turun dari {dasar.format_ukuran(ukuran_awal)} "
            f"menjadi {dasar.format_ukuran(ukuran_akhir)} ({selisih:.1f}% lebih kecil)",
        )


@daftarkan_layanan("kompres-pdf")
def kompres_pdf(konteks: KonteksPemrosesan) -> None:
    """
    Mengompres dokumen sesuai tingkat yang dipilih.

    Parameter formulir:
        tingkat: ringan, seimbang, atau kuat.
        hapus_metadata: Menghapus metadata dokumen.
        hapus_anotasi: Menghapus anotasi dan komentar.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    tingkat = konteks.ambil_pilihan("tingkat", "seimbang")
    profil = PROFIL_KOMPRESI.get(tingkat, PROFIL_KOMPRESI["seimbang"])
    hapus_anotasi = konteks.ambil_boolean("hapus_anotasi")

    penulis = PdfWriter()

    for indeks, halaman in enumerate(pembaca.pages):
        if indeks % 10 == 0:
            konteks.laporkan(int(8 + (indeks / total) * 70), "Mengompres halaman")

        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)

        _optimalkan_gambar_halaman(halaman, profil["dpi"], profil["kualitas"], lebar, tinggi)

        if profil["kompres_isi"]:
            try:
                halaman.compress_content_streams()
            except Exception:  # noqa: BLE001
                pass

        if hapus_anotasi and "/Annots" in halaman:
            del halaman["/Annots"]

        penulis.add_page(halaman)

    if konteks.ambil_boolean("hapus_metadata"):
        _kosongkan_metadata(penulis)

    konteks.laporkan(88, "Menyusun ulang struktur berkas")
    try:
        penulis.compress_identical_objects()
    except Exception:  # noqa: BLE001
        pass

    _tulis_dan_laporkan(konteks, penulis, "terkompresi")


def _kosongkan_metadata(penulis: PdfWriter) -> None:
    """Menghapus metadata dokumen dan paket XMP."""
    try:
        penulis.metadata = None
    except Exception:  # noqa: BLE001
        pass

    try:
        penulis.xmp_metadata = None
    except Exception:  # noqa: BLE001
        pass


@daftarkan_layanan("optimasi-gambar")
def optimasi_gambar(konteks: KonteksPemrosesan) -> None:
    """
    Mengompres ulang seluruh gambar di dalam dokumen.

    Parameter formulir:
        kualitas: Kualitas JPEG.
        dpi_maks: Resolusi maksimum gambar.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    kualitas = max(20, min(95, konteks.ambil_bulat("kualitas", 75)))
    dpi_maks = max(72, min(300, konteks.ambil_bulat("dpi_maks", 150)))

    penulis = PdfWriter()

    # Halaman harus dimiliki oleh PdfWriter terlebih dahulu. Tanpa langkah
    # ini, penggantian gambar akan ditolak oleh pypdf sehingga tidak ada
    # gambar yang benar-benar dioptimalkan.
    penulis.append(pembaca)

    jumlah_gambar = 0

    for indeks, halaman in enumerate(penulis.pages):
        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)
        jumlah_gambar += _optimalkan_gambar_halaman(halaman, dpi_maks, kualitas, lebar, tinggi)
        konteks.laporkan(int(8 + (indeks / total) * 80), "Mengoptimalkan gambar")

    if jumlah_gambar == 0:
        raise GalatPemrosesan(
            "Dokumen ini tidak memiliki gambar yang dapat dioptimalkan. "
            "Gunakan alat Kompres PDF untuk mengurangi ukuran berkas."
        )

    konteks.laporkan(92, f"{jumlah_gambar} gambar dioptimalkan")
    _tulis_dan_laporkan(konteks, penulis, "gambar-dioptimalkan")


@daftarkan_layanan("kurangi-resolusi")
def kurangi_resolusi(konteks: KonteksPemrosesan) -> None:
    """
    Menurunkan resolusi dengan merender ulang setiap halaman.

    Parameter formulir:
        dpi: Resolusi target.
        kualitas: Kualitas JPEG.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    dpi = max(60, min(300, konteks.ambil_bulat("dpi", 110)))
    kualitas = max(30, min(95, konteks.ambil_bulat("kualitas", 72)))

    penulis = PdfWriter()

    for indeks, halaman in enumerate(pembaca.pages):
        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)
        gambar = dasar.render_halaman(jalur, indeks, dpi=dpi)
        penulis.add_page(dasar.halaman_dari_gambar(gambar, lebar, tinggi, kualitas=kualitas))
        konteks.laporkan(int(8 + (indeks / total) * 80), "Menurunkan resolusi halaman")

    _tulis_dan_laporkan(konteks, penulis, f"resolusi-{dpi}dpi")


@daftarkan_layanan("hapus-metadata")
def hapus_metadata(konteks: KonteksPemrosesan) -> None:
    """
    Menghapus metadata dari dokumen.

    Parameter formulir:
        pertahankan_judul: Mempertahankan judul dokumen bila tersedia.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)

    judul = ""
    if konteks.ambil_boolean("pertahankan_judul", True):
        try:
            judul = (pembaca.metadata or {}).get("/Title", "") or ""
        except Exception:  # noqa: BLE001
            judul = ""

    penulis = PdfWriter()
    for halaman in pembaca.pages:
        penulis.add_page(halaman)

    _kosongkan_metadata(penulis)

    if judul:
        penulis.add_metadata({"/Title": judul})

    _tulis_dan_laporkan(konteks, penulis, "tanpa-metadata")


@daftarkan_layanan("ratakan-pdf")
def ratakan_pdf(konteks: KonteksPemrosesan) -> None:
    """
    Meratakan formulir dan anotasi menjadi isi halaman.

    Parameter formulir:
        gabung_gambar: Meratakan seluruh halaman menjadi gambar.
        dpi: Resolusi render bila gabung_gambar aktif.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)
    gabung_gambar = konteks.ambil_boolean("gabung_gambar")
    dpi = max(72, min(300, konteks.ambil_bulat("dpi", 150)))

    penulis = PdfWriter()
    penulis.append(pembaca)

    # Ratakan kolom formulir interaktif bila ada.
    try:
        penulis.update_page_form_field_values(None, {}, auto_regenerate=False, flatten=True)
    except Exception:  # noqa: BLE001 - dokumen tanpa formulir wajar mengalami ini
        pass

    if gabung_gambar:
        penulis_gambar = PdfWriter()
        for indeks, halaman in enumerate(penulis.pages):
            lebar = float(halaman.mediabox.width)
            tinggi = float(halaman.mediabox.height)
            gambar = dasar.render_halaman(jalur, indeks, dpi=dpi)
            penulis_gambar.add_page(dasar.halaman_dari_gambar(gambar, lebar, tinggi))
            konteks.laporkan(int(8 + (indeks / total) * 80), "Meratakan halaman")
        _tulis_dan_laporkan(konteks, penulis_gambar, "diratakan-gambar")
        return

    _tulis_dan_laporkan(konteks, penulis, "diratakan")


@daftarkan_layanan("perbaiki-pdf")
def perbaiki_pdf(konteks: KonteksPemrosesan) -> None:
    """
    Mencoba memulihkan dokumen yang strukturnya rusak.

    Parameter formulir:
        buang_halaman_rusak: Melewati halaman yang gagal dibaca.
    """
    jalur = konteks.masukan()
    buang_rusak = konteks.ambil_boolean("buang_halaman_rusak", True)

    try:
        pembaca = PdfReader(str(jalur), strict=False)
    except Exception as galat:  # noqa: BLE001
        raise GalatPemrosesan(
            "Struktur dokumen terlalu rusak untuk dipulihkan. "
            "Coba buka dokumen pada aplikasi pembaca PDF lain lalu simpan ulang."
        ) from galat

    penulis = PdfWriter()
    berhasil = 0
    gagal = 0
    total = len(pembaca.pages)

    for indeks in range(total):
        try:
            halaman = pembaca.pages[indeks]
            # Sentuh isi halaman agar galat baca terdeteksi lebih awal.
            _ = halaman.mediabox
            penulis.add_page(halaman)
            berhasil += 1
        except Exception:  # noqa: BLE001
            gagal += 1
            if not buang_rusak:
                raise GalatPemrosesan(
                    f"Halaman {indeks + 1} rusak dan tidak dapat dipulihkan. "
                    "Aktifkan opsi melewati halaman rusak untuk melanjutkan."
                )

        if indeks % 20 == 0:
            konteks.laporkan(int(8 + (indeks / max(total, 1)) * 80), "Memulihkan halaman")

    if berhasil == 0:
        raise GalatPemrosesan("Tidak ada halaman yang berhasil dipulihkan dari dokumen ini.")

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    tujuan = konteks.direktori_keluaran / f"{akar}-diperbaiki.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    konteks.tambah_keluaran(
        tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan)
    )

    pesan = f"{berhasil} halaman berhasil dipulihkan"
    if gagal:
        pesan += f", {gagal} halaman rusak dilewati"
    konteks.laporkan(96, pesan)
