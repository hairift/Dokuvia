"""
Layanan tata letak halaman.

Mencakup pemotongan margin, penyeragaman ukuran halaman, dan perubahan
orientasi halaman.
"""

from __future__ import annotations

from pypdf import PdfWriter

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.registri import daftarkan_layanan


def _simpan(konteks: KonteksPemrosesan, penulis: PdfWriter, akhiran: str) -> None:
    """Menyimpan hasil ke berkas keluaran dengan akhiran nama tertentu."""
    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    tujuan = konteks.direktori_keluaran / f"{akar}-{akhiran}.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    total = dasar.verifikasi_pdf(tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=total)


@daftarkan_layanan("potong-halaman")
def potong_halaman(konteks: KonteksPemrosesan) -> None:
    """
    Memangkas margin halaman.

    Parameter formulir:
        atas, bawah, kiri, kanan: Besar margin dalam poin.
        halaman: Halaman yang dipotong.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    atas = max(0.0, konteks.ambil_angka("atas", 0))
    bawah = max(0.0, konteks.ambil_angka("bawah", 0))
    kiri = max(0.0, konteks.ambil_angka("kiri", 0))
    kanan = max(0.0, konteks.ambil_angka("kanan", 0))

    if atas + bawah + kiri + kanan <= 0:
        raise GalatPemrosesan("Isi minimal satu nilai margin agar halaman benar-benar terpotong.")

    dipilih = set(dasar.parse_halaman(konteks.ambil_teks("halaman"), total))

    penulis = PdfWriter()
    for nomor in range(1, total + 1):
        halaman = pembaca.pages[nomor - 1]
        if nomor in dipilih:
            halaman = dasar.potong_halaman(halaman, atas, bawah, kiri, kanan)
        penulis.add_page(halaman)

    konteks.laporkan(90, "Menerapkan pemotongan")
    _simpan(konteks, penulis, "terpotong")


@daftarkan_layanan("ubah-ukuran-halaman")
def ubah_ukuran_halaman(konteks: KonteksPemrosesan) -> None:
    """
    Menyeragamkan ukuran seluruh halaman.

    Parameter formulir:
        ukuran: Nama ukuran kertas tujuan.
        sesuaikan_isi: Menskalakan isi agar sesuai ukuran baru.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    nama_ukuran = konteks.ambil_pilihan("ukuran", "a4")
    sesuaikan = konteks.ambil_boolean("sesuaikan_isi", True)

    if nama_ukuran not in dasar.UKURAN_KERTAS:
        raise GalatPemrosesan("Ukuran kertas tidak dikenal.")

    lebar, tinggi = dasar.ukuran_kertas(nama_ukuran, "potret")

    penulis = PdfWriter()
    for indeks, halaman in enumerate(pembaca.pages, start=1):
        if indeks % 25 == 0:
            konteks.laporkan(int(10 + (indeks / total) * 75), "Menyesuaikan ukuran halaman")

        lebar_lama = float(halaman.mediabox.width)
        tinggi_lama = float(halaman.mediabox.height)

        # Pertahankan orientasi asli agar halaman lanskap tidak terbalik.
        if lebar_lama > tinggi_lama:
            target = (tinggi, lebar)
        else:
            target = (lebar, tinggi)

        penulis.add_page(
            dasar.ganti_ukuran_halaman(halaman, target[0], target[1], sesuaikan)
        )

    _simpan(konteks, penulis, f"ukuran-{nama_ukuran}")


@daftarkan_layanan("ubah-orientasi")
def ubah_orientasi(konteks: KonteksPemrosesan) -> None:
    """
    Mengubah orientasi halaman menjadi lanskap atau potret.

    Parameter formulir:
        orientasi: "lanskap" atau "potret".
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)

    orientasi = konteks.ambil_pilihan("orientasi", "lanskap")
    if orientasi not in {"lanskap", "potret"}:
        raise GalatPemrosesan("Orientasi harus lanskap atau potret.")

    penulis = PdfWriter()
    for halaman in pembaca.pages:
        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)

        butuh_lanskap = orientasi == "lanskap" and lebar < tinggi
        butuh_potret = orientasi == "potret" and lebar > tinggi

        if butuh_lanskap or butuh_potret:
            # Putar isi lalu tukar dimensi halaman agar tidak terpotong.
            halaman = halaman.rotate(90)
            halaman = dasar.ganti_ukuran_halaman(halaman, tinggi, lebar, sesuaikan_isi=True)

        penulis.add_page(halaman)

    _simpan(konteks, penulis, f"orientasi-{orientasi}")
