"""
Pengujian alat kategori Konversi.

Setiap hasil konversi dibuka kembali memakai pustaka pembaca format tujuan.
Untuk dokumen kantor, isi paragraf dan sel diperiksa langsung agar terbukti
bahwa teks asli benar-benar berpindah, bukan hanya terbentuk berkas kosong.
"""

from __future__ import annotations

import io
import json
import unittest
from pathlib import Path

from django.test import TestCase
from PIL import Image

from aplikasi.pemrosesan.layanan.konversi_masuk import mesin_konversi_tersedia
from aplikasi.pemrosesan.models import StatusPekerjaan
from pengujian.berkas.pembuat import (
    TEKS_JUDUL,
    TEKS_PENANDA,
    buat_docx,
    buat_html,
    buat_jpg,
    buat_odt,
    buat_pdf,
    buat_png,
    buat_pptx,
    buat_txt,
    buat_xlsx,
)
from pengujian.uji.alat_bantu import (
    baca_pdf,
    baca_teks,
    berkas_tunggal,
    buka_gambar,
    jalankan_alat,
    jumlah_halaman,
    keluaran,
    teks_pdf,
)

ALASAN_LIBREOFFICE = "LibreOffice tidak terpasang pada mesin ini."


class UjiKonversiPdfKeFormatLain(TestCase):
    """Menguji konversi dari PDF ke format lain."""

    def test_pdf_ke_txt_menghasilkan_teks_asli(self):
        """Berkas teks hasil harus memuat teks yang ada pada PDF asal."""
        pekerjaan = jalankan_alat("pdf-ke-txt", [("a.pdf", buat_pdf(2))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        isi = baca_teks(berkas_tunggal(pekerjaan))

        self.assertIn(TEKS_PENANDA, isi)
        self.assertIn(f"{TEKS_JUDUL} 1", isi)
        self.assertIn(f"{TEKS_JUDUL} 2", isi)

    def test_pdf_ke_json_menghasilkan_struktur_sah(self):
        """Berkas JSON hasil harus dapat diurai dan memuat kata dokumen."""
        pekerjaan = jalankan_alat("pdf-ke-json", [("a.pdf", buat_pdf(2))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        data = json.loads(baca_teks(berkas_tunggal(pekerjaan)))

        self.assertIsInstance(data, dict)
        teks_gabungan = json.dumps(data, ensure_ascii=False)
        self.assertIn(TEKS_PENANDA, teks_gabungan)

    def test_pdf_ke_html_menghasilkan_html_berisi_teks(self):
        """Berkas HTML hasil harus memuat teks dokumen di dalam penanda HTML."""
        pekerjaan = jalankan_alat("pdf-ke-html", [("a.pdf", buat_pdf(1))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        isi = baca_teks(berkas_tunggal(pekerjaan))

        self.assertIn("<html", isi.lower())
        self.assertIn(TEKS_PENANDA, isi)

    def test_pdf_ke_markdown_menghasilkan_teks_dokumen(self):
        """Berkas markdown hasil harus memuat teks dokumen."""
        pekerjaan = jalankan_alat("pdf-ke-markdown", [("a.pdf", buat_pdf(1))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertIn(TEKS_PENANDA, baca_teks(berkas_tunggal(pekerjaan)))

    def test_pdf_ke_png_menghasilkan_gambar_sah(self):
        """Setiap halaman harus menjadi berkas PNG yang dapat dibuka."""
        pekerjaan = jalankan_alat("pdf-ke-png", [("a.pdf", buat_pdf(2))], {"dpi": 80})

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        daftar = keluaran(pekerjaan)
        self.assertTrue(daftar)

        for berkas in daftar:
            if berkas.ekstensi == "png":
                gambar = buka_gambar(berkas)
                self.assertGreater(gambar.width, 100)
                self.assertGreater(gambar.height, 100)

    def test_pdf_ke_jpg_menghasilkan_jpeg_sah(self):
        """Hasil konversi ke JPEG harus berupa gambar JPEG yang dapat dibuka."""
        pekerjaan = jalankan_alat("pdf-ke-jpg", [("a.pdf", buat_pdf(1))], {"dpi": 80})

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        berkas = next(b for b in keluaran(pekerjaan) if b.ekstensi in {"jpg", "jpeg"})
        self.assertEqual(buka_gambar(berkas).format, "JPEG")

    def test_pdf_ke_word_menghasilkan_docx_berisi_teks(self):
        """Dokumen Word hasil harus dapat dibuka dan memuat teks asal."""
        from docx import Document

        pekerjaan = jalankan_alat("pdf-ke-word", [("a.pdf", buat_pdf(1))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        berkas = berkas_tunggal(pekerjaan)
        self.assertEqual(berkas.ekstensi, "docx")

        dokumen = Document(str(berkas.jalur_lengkap))
        isi = "\n".join(paragraf.text for paragraf in dokumen.paragraphs)
        self.assertIn(TEKS_PENANDA, isi)

    def test_pdf_ke_excel_menghasilkan_xlsx_berisi_teks(self):
        """Buku kerja hasil harus dapat dibuka dan memuat teks asal."""
        from openpyxl import load_workbook

        pekerjaan = jalankan_alat("pdf-ke-excel", [("a.pdf", buat_pdf(1))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        berkas = berkas_tunggal(pekerjaan)
        self.assertEqual(berkas.ekstensi, "xlsx")

        buku = load_workbook(str(berkas.jalur_lengkap))
        sel: list[str] = []
        for lembar in buku.worksheets:
            for baris in lembar.iter_rows(values_only=True):
                sel.extend(str(nilai) for nilai in baris if nilai is not None)

        self.assertTrue(any(TEKS_PENANDA in nilai for nilai in sel), msg=f"Sel: {sel[:10]}")

    def test_pdf_ke_powerpoint_menghasilkan_slide_bergambar(self):
        """
        Setiap halaman harus menjadi satu slide berisi gambar halaman.

        Alat ini merender halaman sebagai gambar agar tampilan tetap identik
        dengan dokumen asli, sehingga isi slide diperiksa lewat jumlah slide
        dan keberadaan gambar, bukan lewat kotak teks.
        """
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE

        pekerjaan = jalankan_alat("pdf-ke-powerpoint", [("a.pdf", buat_pdf(2))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        berkas = berkas_tunggal(pekerjaan)
        self.assertEqual(berkas.ekstensi, "pptx")

        presentasi = Presentation(str(berkas.jalur_lengkap))
        self.assertEqual(len(presentasi.slides), 2)

        for nomor, slide in enumerate(presentasi.slides, start=1):
            gambar = [
                bentuk
                for bentuk in slide.shapes
                if bentuk.shape_type == MSO_SHAPE_TYPE.PICTURE
            ]
            with self.subTest(slide=nomor):
                self.assertEqual(len(gambar), 1, msg=f"Slide {nomor} tanpa gambar halaman.")

    def test_pdf_ke_pdfa_menghasilkan_pdf_sah(self):
        """Hasil penandaan PDF/A harus tetap berupa PDF yang dapat dibuka."""
        pekerjaan = jalankan_alat("pdf-ke-pdfa", [("a.pdf", buat_pdf(1))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(jumlah_halaman(hasil), 1)
        self.assertIn(TEKS_PENANDA, teks_pdf(hasil))


class UjiKonversiKePdf(TestCase):
    """Menguji konversi dari berbagai format menjadi PDF."""

    def test_gambar_ke_pdf_menghasilkan_satu_halaman(self):
        """Satu gambar harus menjadi PDF satu halaman."""
        pekerjaan = jalankan_alat(
            "gambar-ke-pdf", [("foto.png", buat_png())], {"tata_letak": "satu_per_halaman"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertEqual(jumlah_halaman(berkas_tunggal(pekerjaan)), 1)

    def test_beberapa_gambar_menjadi_beberapa_halaman(self):
        """Tiga gambar harus menjadi PDF tiga halaman."""
        berkas = [(f"foto-{i}.png", buat_png()) for i in range(3)]
        pekerjaan = jalankan_alat(
            "gambar-ke-pdf", berkas, {"tata_letak": "satu_per_halaman"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertEqual(jumlah_halaman(berkas_tunggal(pekerjaan)), 3)

    def test_jpg_ke_pdf_menerima_banyak_gambar(self):
        """Dua gambar JPEG harus menjadi PDF dua halaman."""
        berkas = [("a.jpg", buat_jpg()), ("b.jpg", buat_jpg())]
        pekerjaan = jalankan_alat("jpg-ke-pdf", berkas, {"tata_letak": "satu_per_halaman"})

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertEqual(jumlah_halaman(berkas_tunggal(pekerjaan)), 2)

    def test_png_ke_pdf_menghormati_orientasi_lanskap(self):
        """Orientasi lanskap harus membuat lebar halaman lebih besar."""
        pekerjaan = jalankan_alat(
            "png-ke-pdf", [("a.png", buat_png())], {"orientasi": "lanskap"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        kotak = baca_pdf(berkas_tunggal(pekerjaan)).pages[0].mediabox
        self.assertGreater(float(kotak.width), float(kotak.height))

    def test_txt_ke_pdf_memuat_isi_teks(self):
        """Isi berkas teks harus muncul kembali saat teks PDF diekstrak."""
        pekerjaan = jalankan_alat("txt-ke-pdf", [("catatan.txt", buat_txt())])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertIn(TEKS_PENANDA, teks_pdf(berkas_tunggal(pekerjaan)))

    def test_html_ke_pdf_memuat_judul_dan_paragraf(self):
        """Judul dan paragraf HTML harus terbaca pada PDF hasil."""
        pekerjaan = jalankan_alat("html-ke-pdf", [("halaman.html", buat_html())])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        isi = teks_pdf(berkas_tunggal(pekerjaan))
        self.assertIn(TEKS_PENANDA, isi)

    @unittest.skipUnless(mesin_konversi_tersedia(), ALASAN_LIBREOFFICE)
    def test_word_ke_pdf_memuat_isi_dokumen(self):
        """Isi dokumen Word harus terbaca pada PDF hasil."""
        pekerjaan = jalankan_alat("word-ke-pdf", [("laporan.docx", buat_docx())])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertIn(TEKS_PENANDA, teks_pdf(berkas_tunggal(pekerjaan)))

    @unittest.skipUnless(mesin_konversi_tersedia(), ALASAN_LIBREOFFICE)
    def test_excel_ke_pdf_memuat_isi_sel(self):
        """Isi sel buku kerja harus terbaca pada PDF hasil."""
        pekerjaan = jalankan_alat("excel-ke-pdf", [("data.xlsx", buat_xlsx())])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertIn(TEKS_PENANDA, teks_pdf(berkas_tunggal(pekerjaan)))

    @unittest.skipUnless(mesin_konversi_tersedia(), ALASAN_LIBREOFFICE)
    def test_odf_ke_pdf_memuat_isi_dokumen(self):
        """Isi dokumen OpenDocument harus terbaca pada PDF hasil."""
        pekerjaan = jalankan_alat("odf-ke-pdf", [("catatan.odt", buat_odt())])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertIn(TEKS_PENANDA, teks_pdf(berkas_tunggal(pekerjaan)))

    @unittest.skipUnless(mesin_konversi_tersedia(), ALASAN_LIBREOFFICE)
    def test_powerpoint_ke_pdf_memuat_isi_slide(self):
        """Isi slide harus terbaca pada PDF hasil."""
        pekerjaan = jalankan_alat("powerpoint-ke-pdf", [("slide.pptx", buat_pptx())])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertIn(TEKS_PENANDA, teks_pdf(berkas_tunggal(pekerjaan)))

    def test_konversi_tanpa_libreoffice_memberi_pesan_jelas(self):
        """Bila LibreOffice tidak ada, pesan galat harus menyebut cara memperbaikinya."""
        if mesin_konversi_tersedia():
            self.skipTest("LibreOffice tersedia, pengujian pesan galat dilewati.")

        pekerjaan = jalankan_alat("word-ke-pdf", [("laporan.docx", buat_docx())])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.GAGAL)
        self.assertIn("LibreOffice", pekerjaan.galat)


class UjiValidasiUnggahan(TestCase):
    """Menguji penolakan berkas yang tidak sesuai jenis masukan alat."""

    def test_ekstensi_tidak_sesuai_ditolak(self):
        """Alat konversi gambar harus menolak berkas PDF."""
        pekerjaan = jalankan_alat("gambar-ke-pdf", [("dokumen.pdf", buat_pdf(1))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.GAGAL)
        self.assertTrue(pekerjaan.galat.strip())

    def test_isi_bukan_pdf_ditolak(self):
        """Berkas berekstensi PDF tetapi berisi teks biasa harus ditolak."""
        pekerjaan = jalankan_alat("pdf-ke-txt", [("palsu.pdf", b"ini bukan dokumen pdf")])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.GAGAL)
        self.assertTrue(pekerjaan.galat.strip())
