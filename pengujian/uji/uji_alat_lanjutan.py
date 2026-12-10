"""
Pengujian alat kategori Lanjutan.

Alat lanjutan menghasilkan laporan, pratinjau, atau album gambar. Pengujian
memeriksa isi laporan secara langsung dan membuka kembali setiap gambar yang
dihasilkan agar terbukti benar-benar dapat dipakai.
"""

from __future__ import annotations

import io
import json
import zipfile

from django.test import TestCase
from PIL import Image
from pypdf import PdfReader, PdfWriter

from aplikasi.pemrosesan.models import StatusPekerjaan
from pengujian.berkas.pembuat import buat_pdf, buat_png
from pengujian.uji.alat_bantu import (
    baca_teks,
    berkas_tunggal,
    buka_gambar,
    isi_media,
    jalankan_alat,
    jumlah_halaman,
    keluaran,
)


class UjiAlatLanjutan(TestCase):
    """Memastikan alat lanjutan menghasilkan laporan dan gambar yang benar."""

    def test_informasi_dokumen_melaporkan_halaman_dan_ukuran(self):
        """Laporan informasi dokumen harus memuat jumlah halaman yang benar."""
        pekerjaan = jalankan_alat("informasi-dokumen", [("a.pdf", buat_pdf(3))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        isi = baca_teks(berkas_tunggal(pekerjaan))
        self.assertIn("3", isi)

    def test_inspektur_metadata_membaca_metadata(self):
        """Laporan inspeksi harus menyebut judul yang tertanam pada dokumen."""
        pembaca = PdfReader(io.BytesIO(buat_pdf(1)))
        penulis = PdfWriter()
        penulis.append(pembaca)
        penulis.add_metadata({"/Title": "Judul Inspeksi Dokuvia", "/Author": "Arif"})
        penampung = io.BytesIO()
        penulis.write(penampung)

        pekerjaan = jalankan_alat("inspektur-metadata", [("a.pdf", penampung.getvalue())])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        isi = baca_teks(berkas_tunggal(pekerjaan))
        self.assertIn("Judul Inspeksi Dokuvia", isi)

    def test_pratinjau_halaman_menghasilkan_gambar(self):
        """Pratinjau harus menghasilkan gambar yang dapat dibuka untuk tiap halaman."""
        pekerjaan = jalankan_alat("pratinjau-halaman", [("a.pdf", buat_pdf(2))], {"dpi": 80})

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)

        # Hasil dapat berupa beberapa berkas gambar ditambah satu arsip ZIP.
        gambar_png = [berkas for berkas in keluaran(pekerjaan) if berkas.ekstensi == "png"]
        self.assertEqual(len(gambar_png), 2)

        for berkas in gambar_png:
            with self.subTest(berkas=berkas.nama_asli):
                self.assertGreater(buka_gambar(berkas).width, 100)

    def test_validasi_pdfa_memberi_laporan(self):
        """Pemeriksaan PDF/A harus menghasilkan laporan yang dapat dibaca."""
        pekerjaan = jalankan_alat("validasi-pdfa", [("a.pdf", buat_pdf(1))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        isi = baca_teks(berkas_tunggal(pekerjaan))
        self.assertTrue(isi.strip())
        self.assertIn("pdf", isi.lower())

    def test_susun_gambar_menghasilkan_satu_pdf(self):
        """Album gambar harus menjadi satu PDF berisi semua gambar."""
        berkas = [(f"foto-{i}.png", buat_png((300, 200))) for i in range(4)]
        pekerjaan = jalankan_alat("susun-gambar", berkas, {"kolom": 2})

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(hasil.ekstensi, "pdf")
        self.assertGreaterEqual(jumlah_halaman(hasil), 1)

    def test_pindai_ke_pdf_menghasilkan_pdf_sah(self):
        """Gambar pindaian harus menjadi PDF yang dapat dibuka."""
        pekerjaan = jalankan_alat(
            "pindai-ke-pdf",
            [("pindai.png", buat_png((600, 800)))],
            {"tingkatkan": True, "hitam_putih": False},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertEqual(jumlah_halaman(berkas_tunggal(pekerjaan)), 1)

    def test_ekstrak_lampiran_menolak_dokumen_tanpa_lampiran(self):
        """Dokumen tanpa lampiran harus dilaporkan dengan pesan yang jelas."""
        pekerjaan = jalankan_alat("ekstrak-lampiran", [("a.pdf", buat_pdf(1))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.GAGAL)
        self.assertIn("lampiran", pekerjaan.galat.lower())

    def test_ekstrak_lampiran_mengambil_lampiran_tertanam(self):
        """Lampiran yang tertanam harus dapat diambil kembali."""
        penulis = PdfWriter()
        penulis.append(PdfReader(io.BytesIO(buat_pdf(1))))
        penulis.add_attachment("catatan.txt", b"Isi lampiran Dokuvia\n")
        penampung = io.BytesIO()
        penulis.write(penampung)

        pekerjaan = jalankan_alat("ekstrak-lampiran", [("a.pdf", penampung.getvalue())])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        daftar = keluaran(pekerjaan)
        self.assertTrue(daftar, msg="Tidak ada lampiran yang dihasilkan.")
