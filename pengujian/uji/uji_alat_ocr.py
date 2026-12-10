"""
Pengujian alat kategori OCR dan Kecerdasan Dokumen.

Dokumen uji pada berkas ini sengaja dibuat sebagai gambar tanpa lapisan
teks. Dengan begitu, teks hanya dapat diperoleh kembali melalui pengenalan
karakter, sehingga pengujian benar-benar membuktikan bahwa OCR bekerja.
"""

from __future__ import annotations

import io
import json
import unittest
import zipfile
from pathlib import Path

from django.test import TestCase
from PIL import Image

from aplikasi.pemrosesan.layanan.ocr import mesin_ocr_tersedia
from aplikasi.pemrosesan.models import StatusPekerjaan
from pengujian.berkas.pembuat import (
    TEKS_JUDUL,
    TEKS_PENANDA,
    buat_pdf,
    buat_pdf_pindaian,
    buat_pdf_tabel,
)
from pengujian.uji.alat_bantu import (
    baca_pdf,
    baca_teks,
    berkas_tunggal,
    buka_gambar,
    isi_media,
    jalankan_alat,
    jumlah_halaman,
    keluaran,
    teks_pdf,
)

ALASAN_OCR = "Tesseract tidak terpasang pada mesin ini."


class UjiEkstraksiTeks(TestCase):
    """Menguji alat ekstraksi teks dan metadata dari PDF berlapis teks."""

    def test_ekstrak_teks_menghasilkan_isi_dokumen(self):
        """Berkas teks hasil harus memuat isi dokumen asal."""
        pekerjaan = jalankan_alat("ekstrak-teks", [("a.pdf", buat_pdf(2))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        isi = baca_teks(berkas_tunggal(pekerjaan))

        self.assertIn(TEKS_PENANDA, isi)
        self.assertIn(f"{TEKS_JUDUL} 1", isi)

    def test_ekstrak_teks_format_json_dapat_diurai(self):
        """Format JSON harus menghasilkan struktur yang sah."""
        pekerjaan = jalankan_alat(
            "ekstrak-teks", [("a.pdf", buat_pdf(1))], {"format_keluaran": "json"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        data = json.loads(baca_teks(berkas_tunggal(pekerjaan)))
        self.assertIn(TEKS_PENANDA, json.dumps(data, ensure_ascii=False))

    def test_ekstrak_teks_format_markdown(self):
        """Format markdown harus tetap memuat isi dokumen."""
        pekerjaan = jalankan_alat(
            "ekstrak-teks", [("a.pdf", buat_pdf(1))], {"format_keluaran": "markdown"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertIn(TEKS_PENANDA, baca_teks(berkas_tunggal(pekerjaan)))

    def test_ekstrak_metadata_memuat_jumlah_halaman(self):
        """Laporan metadata harus menyebut jumlah halaman yang benar."""
        pekerjaan = jalankan_alat("ekstrak-metadata", [("a.pdf", buat_pdf(3))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        isi = baca_teks(berkas_tunggal(pekerjaan))
        self.assertIn("3", isi)

    def test_teks_per_halaman_memisahkan_berkas(self):
        """Opsi pisah berkas harus menghasilkan satu berkas per halaman."""
        pekerjaan = jalankan_alat(
            "teks-per-halaman", [("a.pdf", buat_pdf(3))], {"pisah_berkas": True}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        daftar = keluaran(pekerjaan)
        self.assertGreaterEqual(len(daftar), 3)

        gabungan = " ".join(baca_teks(berkas) for berkas in daftar)
        self.assertIn(TEKS_PENANDA, gabungan)

    def test_ekstrak_gambar_menghasilkan_gambar_sah(self):
        """Gambar yang diekstrak harus dapat dibuka kembali."""
        pekerjaan = jalankan_alat(
            "ekstrak-gambar", [("a.pdf", buat_pdf(1, dengan_gambar=True))], {"format": "png"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)

        # Hasil dapat berupa satu arsip ZIP berisi gambar.
        berkas = berkas_tunggal(pekerjaan)
        if berkas.ekstensi == "zip":
            with zipfile.ZipFile(io.BytesIO(isi_media(berkas))) as arsip:
                nama_gambar = [n for n in arsip.namelist() if n.lower().endswith(".png")]
                self.assertTrue(nama_gambar, msg=f"Isi arsip: {arsip.namelist()}")
                gambar = Image.open(io.BytesIO(arsip.read(nama_gambar[0])))
                gambar.load()
                self.assertEqual(gambar.format, "PNG")
        else:
            self.assertEqual(buka_gambar(berkas).format, "PNG")

    def test_ekstrak_gambar_menolak_dokumen_tanpa_gambar(self):
        """Dokumen tanpa gambar harus dilaporkan dengan pesan yang jelas."""
        pekerjaan = jalankan_alat("ekstrak-gambar", [("a.pdf", buat_pdf(1))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.GAGAL)
        self.assertIn("gambar", pekerjaan.galat.lower())

    def test_ekstrak_tabel_menghasilkan_csv(self):
        """Ekstraksi tabel ke CSV harus memuat isi sel yang benar."""
        pekerjaan = jalankan_alat(
            "ekstrak-tabel", [("tabel.pdf", buat_pdf_tabel(3))], {"format": "csv"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        berkas = berkas_tunggal(pekerjaan)
        self.assertEqual(berkas.ekstensi, "csv")

        isi = baca_teks(berkas)
        self.assertIn("Nama Barang", isi)
        self.assertIn("Kertas A4", isi)
        self.assertIn("50000", isi)

    def test_ekstrak_tabel_menghasilkan_xlsx(self):
        """Ekstraksi tabel ke XLSX harus menghasilkan buku kerja berisi sel."""
        from openpyxl import load_workbook

        pekerjaan = jalankan_alat(
            "ekstrak-tabel", [("tabel.pdf", buat_pdf_tabel(3))], {"format": "xlsx"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        berkas = berkas_tunggal(pekerjaan)
        self.assertEqual(berkas.ekstensi, "xlsx")

        buku = load_workbook(str(berkas.jalur_lengkap))
        nilai: list[str] = []
        for lembar in buku.worksheets:
            for baris in lembar.iter_rows(values_only=True):
                nilai.extend(str(sel) for sel in baris if sel is not None)

        self.assertTrue(any("Kertas A4" in sel for sel in nilai), msg=f"Sel: {nilai[:12]}")


@unittest.skipUnless(mesin_ocr_tersedia(), ALASAN_OCR)
class UjiPengenalanKarakter(TestCase):
    """Menguji alat OCR pada dokumen pindaian tanpa lapisan teks."""

    def test_dokumen_uji_benar_benar_tanpa_teks(self):
        """Prasyarat pengujian: PDF pindaian tidak boleh memuat teks."""
        data = buat_pdf_pindaian(1)
        pembaca = baca_pdf(_dokumen_sementara(data))
        self.assertEqual((pembaca.pages[0].extract_text() or "").strip(), "")

    def test_ocr_pdf_mengenali_teks_pindaian(self):
        """Teks pada dokumen pindaian harus dikenali kembali oleh OCR."""
        pekerjaan = jalankan_alat(
            "ocr-pdf", [("pindai.pdf", buat_pdf_pindaian(1))], {"bahasa": "eng"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        isi = baca_teks(berkas_tunggal(pekerjaan)).upper()

        self.assertIn("LAPORAN", isi)
        self.assertIn("RAHASIA", isi)

    def test_ocr_pdf_format_json(self):
        """Keluaran JSON OCR harus dapat diurai dan memuat kata yang dikenali."""
        pekerjaan = jalankan_alat(
            "ocr-pdf",
            [("pindai.pdf", buat_pdf_pindaian(1))],
            {"bahasa": "eng", "format_keluaran": "json"},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        data = json.loads(baca_teks(berkas_tunggal(pekerjaan)))
        self.assertIn("LAPORAN", json.dumps(data, ensure_ascii=False).upper())

    def test_pdf_ke_markdown_ocr_menghasilkan_markdown_berisi_teks(self):
        """Keluaran Markdown OCR harus memuat judul dan kata yang dikenali."""
        pekerjaan = jalankan_alat(
            "pdf-ke-markdown-ocr", [("pindai.pdf", buat_pdf_pindaian(1))], {"bahasa": "eng"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)

        berkas = berkas_tunggal(pekerjaan)
        self.assertEqual(berkas.ekstensi, "md")

        isi = baca_teks(berkas).upper()
        self.assertIn("LAPORAN", isi)
        self.assertIn("RAHASIA", isi)

    def test_pdf_tercari_menambahkan_lapisan_teks(self):
        """
        Hasil pencarian harus dapat dicari kembali.

        Dokumen asal tidak memiliki teks, sedangkan dokumen hasil harus
        memiliki teks yang dapat diekstrak.
        """
        pekerjaan = jalankan_alat(
            "pdf-tercari", [("pindai.pdf", buat_pdf_pindaian(1))], {"bahasa": "eng"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)

        self.assertEqual(jumlah_halaman(hasil), 1)
        isi = teks_pdf(hasil).upper()
        self.assertIn("LAPORAN", isi)

    def test_pdf_ke_json_ocr_menghasilkan_struktur(self):
        """Keluaran JSON OCR terstruktur harus dapat diurai."""
        pekerjaan = jalankan_alat(
            "pdf-ke-json-ocr", [("pindai.pdf", buat_pdf_pindaian(1))], {"bahasa": "eng"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        data = json.loads(baca_teks(berkas_tunggal(pekerjaan)))
        self.assertTrue(data)


def _dokumen_sementara(isi: bytes):
    """Membungkus isi PDF menjadi objek berkas yang dapat dibaca pypdf."""
    import tempfile

    jalur = Path(tempfile.mkdtemp()) / "sementara.pdf"
    jalur.write_bytes(isi)

    class _Berkas:
        jalur_lengkap = jalur

    return _Berkas()
