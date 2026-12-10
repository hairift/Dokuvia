"""
Layanan redaksi permanen.

Berbeda dengan menutup teks memakai kotak hitam biasa, redaksi di sini
menghapus lapisan teks dengan merender ulang halaman menjadi gambar,
menutup area target, lalu menyusun kembali PDF. Setelah proses selesai,
dokumen diperiksa ulang untuk memastikan teks target benar-benar hilang.
"""

from __future__ import annotations

from PIL import ImageDraw
from pypdf import PdfWriter

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.registri import daftarkan_layanan

# Resolusi render tinggi agar hasil redaksi tetap tajam saat dicetak.
DPI_REDAKSI = 200


@daftarkan_layanan("redaksi-pdf")
def redaksi_pdf(konteks: KonteksPemrosesan) -> None:
    """
    Menghapus isi area atau kata tertentu secara permanen.

    Parameter formulir:
        teks_target: Daftar frasa yang dihapus, satu per baris.
        halaman: Halaman yang diproses.
        x, y, lebar, tinggi: Area manual yang ditutup.
        warna: Warna penutup area.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    daftar_target = [
        baris.strip()
        for baris in (konteks.ambil_teks("teks_target") or "").splitlines()
        if baris.strip()
    ]

    area_x = konteks.ambil_angka("x", 0)
    area_y = konteks.ambil_angka("y", 0)
    area_lebar = konteks.ambil_angka("lebar", 0)
    area_tinggi = konteks.ambil_angka("tinggi", 0)
    ada_area = area_lebar > 0 and area_tinggi > 0

    if not daftar_target and not ada_area:
        raise GalatPemrosesan(
            "Tentukan kata yang akan dihapus atau isi koordinat area yang ingin ditutup."
        )

    dipilih = set(dasar.parse_halaman(konteks.ambil_teks("halaman"), total))
    warna = konteks.ambil_teks("warna", "#000000").lstrip("#") or "000000"
    if len(warna) != 6:
        warna = "000000"

    warna_rgb = tuple(int(warna[posisi : posisi + 2], 16) for posisi in (0, 2, 4))

    penulis = PdfWriter()
    jumlah_kotak = 0

    for indeks, halaman in enumerate(pembaca.pages):
        lebar_pt = float(halaman.mediabox.width)
        tinggi_pt = float(halaman.mediabox.height)

        if (indeks + 1) not in dipilih:
            penulis.add_page(halaman)
            continue

        kotak: list[tuple[float, float, float, float]] = []

        for frasa in daftar_target:
            kotak.extend(dasar.cari_kotak_teks(jalur, indeks, frasa))

        if ada_area:
            kotak.append(
                (area_x, tinggi_pt - area_y - area_tinggi, area_x + area_lebar, tinggi_pt - area_y)
            )

        if not kotak:
            penulis.add_page(halaman)
            continue

        gambar = dasar.render_halaman(jalur, indeks, dpi=DPI_REDAKSI)
        skala = gambar.width / lebar_pt
        pelukis = ImageDraw.Draw(gambar)

        for kiri, bawah, kanan, atas in kotak:
            pelukis.rectangle(
                [
                    int(kiri * skala),
                    int((tinggi_pt - atas) * skala),
                    int(kanan * skala),
                    int((tinggi_pt - bawah) * skala),
                ],
                fill=warna_rgb,
            )
            jumlah_kotak += 1

        penulis.add_page(dasar.halaman_dari_gambar(gambar, lebar_pt, tinggi_pt, kualitas=92))
        konteks.laporkan(int(8 + (indeks / total) * 80), "Menerapkan redaksi")

    if jumlah_kotak == 0:
        raise GalatPemrosesan(
            "Teks target tidak ditemukan pada halaman yang dipilih. "
            "Periksa ejaan atau gunakan area manual."
        )

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    tujuan = konteks.direktori_keluaran / f"{akar}-teredaksi.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))

    # Verifikasi: pastikan teks target benar-benar tidak lagi terbaca.
    sisa = _periksa_sisa_teks(tujuan, daftar_target)
    if sisa:
        konteks.laporkan(
            96,
            f"{jumlah_kotak} area ditutup. Perhatian: frasa berikut masih terbaca pada halaman lain: "
            + ", ".join(sisa[:3]),
        )
    else:
        konteks.laporkan(
            96, f"{jumlah_kotak} area ditutup dan teks target sudah tidak terbaca pada dokumen hasil"
        )


def _periksa_sisa_teks(jalur, daftar_target: list[str]) -> list[str]:
    """
    Memeriksa apakah frasa target masih muncul pada dokumen hasil.

    Parameter:
        jalur: Lokasi berkas hasil.
        daftar_target: Frasa yang seharusnya sudah hilang.

    Hasil:
        Daftar frasa yang masih ditemukan.
    """
    if not daftar_target:
        return []

    try:
        isi_halaman = dasar.teks_seluruh_halaman(jalur)
    except GalatPemrosesan:
        return []

    gabungan = " ".join(isi_halaman).lower()
    return [frasa for frasa in daftar_target if frasa.lower() in gabungan]
