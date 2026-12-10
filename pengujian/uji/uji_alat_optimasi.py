"""
Pengujian alat kategori Kompresi dan Optimasi.

Alat optimasi harus menghasilkan berkas yang tetap sah dan dapat dibuka.
Untuk kompresi, ukuran berkas diperiksa agar benar-benar menyusut atau
setidaknya tidak membesar secara tidak wajar.
"""

from __future__ import annotations

from django.test import TestCase

from aplikasi.pemrosesan.models import StatusPekerjaan
from pengujian.berkas.pembuat import TEKS_PENANDA, buat_pdf
from pengujian.uji.alat_bantu import (
    baca_pdf,
    berkas_tunggal,
    isi_media,
    jalankan_alat,
    jumlah_halaman,
    teks_pdf,
)


class UjiAlatOptimasi(TestCase):
    """Memastikan alat optimasi menghasilkan dokumen sah dan lebih ringkas."""

    def test_kompres_pdf_tidak_membesarkan_berkas(self):
        """Hasil kompresi tidak boleh jauh lebih besar daripada berkas asal."""
        asal = buat_pdf(4)
        pekerjaan = jalankan_alat("kompres-pdf", [("a.pdf", asal)], {"tingkat": "kuat"})

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)

        self.assertEqual(jumlah_halaman(hasil), 4)
        self.assertLessEqual(len(isi_media(hasil)), len(asal) + 1024)
        self.assertIn(TEKS_PENANDA, teks_pdf(hasil))

    def test_kompres_pdf_dengan_hapus_metadata(self):
        """Opsi hapus metadata harus mengosongkan judul pada hasil."""
        asal = buat_pdf(1)
        pekerjaan = jalankan_alat(
            "kompres-pdf", [("a.pdf", asal)], {"tingkat": "seimbang", "hapus_metadata": True}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        info = baca_pdf(berkas_tunggal(pekerjaan)).metadata or {}
        self.assertFalse(str(info.get("/Title", "") or "").strip())

    def test_hapus_metadata_mengosongkan_penulis(self):
        """Seluruh metadata penulis harus hilang setelah pembersihan."""
        from pypdf import PdfReader, PdfWriter

        import io

        # Dokumen asal diberi metadata agar pembersihan dapat dibuktikan.
        pembaca = PdfReader(io.BytesIO(buat_pdf(1)))
        penulis = PdfWriter()
        penulis.append(pembaca)
        penulis.add_metadata({"/Title": "Judul Asal", "/Author": "Penulis Asal"})
        penampung = io.BytesIO()
        penulis.write(penampung)

        pekerjaan = jalankan_alat("hapus-metadata", [("a.pdf", penampung.getvalue())])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        info = baca_pdf(berkas_tunggal(pekerjaan)).metadata or {}
        self.assertNotEqual(str(info.get("/Author", "")), "Penulis Asal")

    def test_perbaiki_pdf_mempertahankan_halaman(self):
        """Perbaikan dokumen tidak boleh mengurangi jumlah halaman."""
        pekerjaan = jalankan_alat("perbaiki-pdf", [("a.pdf", buat_pdf(3))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(jumlah_halaman(hasil), 3)
        self.assertIn(TEKS_PENANDA, teks_pdf(hasil))

    def test_ratakan_pdf_menghasilkan_gambar_per_halaman(self):
        """Perataan penuh harus mengubah setiap halaman menjadi gambar."""
        pekerjaan = jalankan_alat(
            "ratakan-pdf", [("a.pdf", buat_pdf(2))], {"gabung_gambar": True, "dpi": 120}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(jumlah_halaman(hasil), 2)

        # Setelah diratakan menjadi gambar, halaman memuat objek gambar dan
        # tidak lagi menyisakan teks yang dapat diekstrak.
        for halaman in baca_pdf(hasil).pages:
            sumber = halaman.get("/Resources", {})
            with self.subTest(halaman=halaman.indirect_reference.idnum):
                self.assertIn("/XObject", sumber)
                self.assertEqual((halaman.extract_text() or "").strip(), "")

    def test_kurangi_resolusi_menghasilkan_pdf_sah(self):
        """Pengurangan resolusi harus tetap menghasilkan PDF yang dapat dibuka."""
        pekerjaan = jalankan_alat(
            "kurangi-resolusi", [("a.pdf", buat_pdf(2))], {"dpi": 100, "kualitas": 70}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertEqual(jumlah_halaman(berkas_tunggal(pekerjaan)), 2)

    def test_optimasi_gambar_menghasilkan_pdf_sah(self):
        """Optimasi gambar harus tetap menghasilkan PDF yang dapat dibuka."""
        pekerjaan = jalankan_alat(
            "optimasi-gambar",
            [("a.pdf", buat_pdf(1, dengan_gambar=True))],
            {"kualitas": 60, "dpi_maks": 150},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertEqual(jumlah_halaman(berkas_tunggal(pekerjaan)), 1)

    def test_optimasi_gambar_menolak_dokumen_tanpa_gambar(self):
        """Dokumen tanpa gambar harus ditolak dengan pesan yang jelas."""
        pekerjaan = jalankan_alat("optimasi-gambar", [("a.pdf", buat_pdf(1))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.GAGAL)
        self.assertIn("gambar", pekerjaan.galat.lower())
