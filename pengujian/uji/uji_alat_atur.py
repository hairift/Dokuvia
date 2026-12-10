"""
Pengujian alat kategori Atur Halaman.

Setiap pengujian menjalankan alat melalui mesin pemrosesan, lalu membuka
kembali berkas hasil untuk memeriksa jumlah halaman, ukuran halaman, dan
isi teksnya. Pemeriksaan kode status saja tidak dipakai karena berkas hasil
bisa saja kosong.
"""

from __future__ import annotations

import io

from django.test import TestCase
from pypdf import PdfReader

from aplikasi.pemrosesan.models import StatusPekerjaan
from pengujian.berkas.pembuat import TEKS_JUDUL, TEKS_PENANDA, buat_pdf
from pengujian.uji.alat_bantu import (
    baca_pdf,
    berkas_tunggal,
    isi_media,
    jalankan_alat,
    jumlah_halaman,
    keluaran,
    teks_pdf,
)


class UjiAlatAturHalaman(TestCase):
    """Memastikan alat pengaturan halaman menghasilkan dokumen yang benar."""

    def test_gabung_pdf_menggabungkan_dua_dokumen(self):
        """Dua dokumen dua halaman harus menjadi satu dokumen empat halaman."""
        pekerjaan = jalankan_alat(
            "gabung-pdf",
            [("satu.pdf", buat_pdf(2)), ("dua.pdf", buat_pdf(2))],
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(jumlah_halaman(hasil), 4)

        isi = teks_pdf(hasil)
        self.assertIn(TEKS_PENANDA, isi)
        self.assertIn(TEKS_JUDUL, isi)

    def test_gabung_pdf_dengan_daftar_isi_menambah_halaman(self):
        """Opsi daftar isi harus menambah satu halaman pembuka."""
        pekerjaan = jalankan_alat(
            "gabung-pdf",
            [("a.pdf", buat_pdf(1)), ("b.pdf", buat_pdf(1))],
            {"daftar_isi": True, "tambah_pemisah": False},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertGreaterEqual(jumlah_halaman(berkas_tunggal(pekerjaan)), 3)

    def test_hapus_halaman_mengurangi_jumlah_halaman(self):
        """Menghapus halaman dua harus menyisakan satu halaman."""
        pekerjaan = jalankan_alat("hapus-halaman", [("a.pdf", buat_pdf(3))], {"halaman": "2"})

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(jumlah_halaman(hasil), 2)

        isi = teks_pdf(hasil)
        self.assertIn(f"{TEKS_JUDUL} 1", isi)
        self.assertIn(f"{TEKS_JUDUL} 3", isi)
        self.assertNotIn(f"{TEKS_JUDUL} 2", isi)

    def test_ekstrak_halaman_mengambil_halaman_tertentu(self):
        """Rentang 2-3 harus menghasilkan tepat dua halaman berisi halaman dua dan tiga."""
        pekerjaan = jalankan_alat(
            "ekstrak-halaman", [("a.pdf", buat_pdf(4))], {"halaman": "2-3"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(jumlah_halaman(hasil), 2)

        isi = teks_pdf(hasil)
        self.assertIn(f"{TEKS_JUDUL} 2", isi)
        self.assertIn(f"{TEKS_JUDUL} 3", isi)
        self.assertNotIn(f"{TEKS_JUDUL} 4", isi)

    def test_duplikat_halaman_menambah_halaman(self):
        """Menduplikasi halaman satu dua kali harus menambah dua halaman."""
        pekerjaan = jalankan_alat(
            "duplikat-halaman",
            [("a.pdf", buat_pdf(2))],
            {"halaman": "1", "jumlah_salinan": 2},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertEqual(jumlah_halaman(berkas_tunggal(pekerjaan)), 4)

    def test_balik_urutan_membalik_halaman(self):
        """Halaman pertama hasil harus berasal dari halaman terakhir dokumen asal."""
        pekerjaan = jalankan_alat("balik-urutan", [("a.pdf", buat_pdf(3))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(jumlah_halaman(hasil), 3)

        halaman_pertama = baca_pdf(hasil).pages[0].extract_text() or ""
        self.assertIn(f"{TEKS_JUDUL} 3", halaman_pertama)

    def test_atur_halaman_mengikuti_urutan_baru(self):
        """Urutan 3,1,2 harus membuat halaman pertama berasal dari halaman tiga."""
        pekerjaan = jalankan_alat(
            "atur-halaman", [("a.pdf", buat_pdf(3))], {"urutan": "3,1,2", "hapus_sisa": True}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(jumlah_halaman(hasil), 3)

        halaman_pertama = baca_pdf(hasil).pages[0].extract_text() or ""
        self.assertIn(f"{TEKS_JUDUL} 3", halaman_pertama)

    def test_susun_ulang_halaman_menerima_urutan_khusus(self):
        """Urutan 2,1 harus menukar posisi dua halaman pertama."""
        pekerjaan = jalankan_alat(
            "susun-ulang-halaman", [("a.pdf", buat_pdf(3))], {"urutan": "2,1,3"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        halaman_pertama = baca_pdf(berkas_tunggal(pekerjaan)).pages[0].extract_text() or ""
        self.assertIn(f"{TEKS_JUDUL} 2", halaman_pertama)

    def test_putar_halaman_mengubah_rotasi(self):
        """Memutar 90 derajat harus mengubah nilai rotasi halaman."""
        pekerjaan = jalankan_alat(
            "putar-halaman", [("a.pdf", buat_pdf(2))], {"sudut": "90", "halaman": ""}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(jumlah_halaman(hasil), 2)

        rotasi = {int(halaman.get("/Rotate", 0) or 0) % 360 for halaman in baca_pdf(hasil).pages}
        self.assertEqual(rotasi, {90})

    def test_halaman_kosong_menambah_halaman(self):
        """Menyisipkan dua halaman kosong harus menambah dua halaman."""
        pekerjaan = jalankan_alat(
            "halaman-kosong",
            [("a.pdf", buat_pdf(2))],
            {"posisi_sisip": 1, "jumlah": 2, "ukuran": "mengikuti"},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertEqual(jumlah_halaman(berkas_tunggal(pekerjaan)), 4)

    def test_potong_halaman_mengecilkan_kotak_media(self):
        """Pemotongan harus mengurangi tinggi kotak media halaman."""
        asal = PdfReader(io.BytesIO(buat_pdf(1)))
        tinggi_asal = float(asal.pages[0].mediabox.height)

        pekerjaan = jalankan_alat(
            "potong-halaman",
            [("a.pdf", buat_pdf(1))],
            {"atas": 40, "bawah": 40, "kiri": 0, "kanan": 0, "halaman": ""},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        tinggi_hasil = float(baca_pdf(berkas_tunggal(pekerjaan)).pages[0].mediabox.height)
        self.assertLess(tinggi_hasil, tinggi_asal)

    def test_ubah_ukuran_halaman_menjadi_a5(self):
        """Ukuran halaman hasil harus mendekati dimensi A5."""
        pekerjaan = jalankan_alat(
            "ubah-ukuran-halaman",
            [("a.pdf", buat_pdf(1))],
            {"ukuran": "a5", "sesuaikan_isi": True},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        kotak = baca_pdf(berkas_tunggal(pekerjaan)).pages[0].mediabox

        # A5 berukuran 148 x 210 mm atau sekitar 420 x 595 poin.
        self.assertAlmostEqual(float(kotak.width), 419.53, delta=2)
        self.assertAlmostEqual(float(kotak.height), 595.28, delta=2)

    def test_ubah_orientasi_menjadi_lanskap(self):
        """Orientasi lanskap harus membuat lebar lebih besar daripada tinggi."""
        pekerjaan = jalankan_alat(
            "ubah-orientasi", [("a.pdf", buat_pdf(1))], {"orientasi": "lanskap"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        kotak = baca_pdf(berkas_tunggal(pekerjaan)).pages[0].mediabox
        self.assertGreater(float(kotak.width), float(kotak.height))

    def test_rentang_halaman_mengambil_rentang_tertentu(self):
        """Rentang 2-3 dari dokumen empat halaman harus menghasilkan dua halaman."""
        pekerjaan = jalankan_alat(
            "rentang-halaman",
            [("a.pdf", buat_pdf(4))],
            {"halaman_awal": 2, "halaman_akhir": 3},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertEqual(jumlah_halaman(berkas_tunggal(pekerjaan)), 2)

    def test_pisah_pdf_menghasilkan_beberapa_berkas(self):
        """Mode setiap halaman harus menghasilkan berkas terpisah atau satu arsip ZIP."""
        pekerjaan = jalankan_alat(
            "pisah-pdf",
            [("a.pdf", buat_pdf(3))],
            {"mode": "setiap_halaman", "gabung_zip": True},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        daftar = keluaran(pekerjaan)
        self.assertTrue(daftar, msg="Tidak ada berkas hasil yang dibuat.")

        # Hasil boleh berupa arsip ZIP berisi beberapa PDF, beberapa berkas PDF
        # terpisah, atau keduanya sekaligus. Nama berkas dihimpun dalam
        # himpunan agar satu berkas yang muncul dua kali tidak dihitung ganda.
        import zipfile

        nama_pdf: set[str] = set()
        for berkas in daftar:
            if berkas.ekstensi == "zip":
                with zipfile.ZipFile(io.BytesIO(isi_media(berkas))) as arsip:
                    nama_pdf.update(
                        nama for nama in arsip.namelist() if nama.lower().endswith(".pdf")
                    )
            elif berkas.ekstensi == "pdf":
                nama_pdf.add(berkas.nama_asli)

        self.assertEqual(len(nama_pdf), 3, msg=f"Berkas PDF hasil: {sorted(nama_pdf)}")

    def test_berkas_bukan_pdf_ditolak(self):
        """Alat pengaturan halaman harus menolak berkas yang bukan PDF."""
        pekerjaan = jalankan_alat("gabung-pdf", [("palsu.pdf", b"bukan pdf sama sekali")])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.GAGAL)
        self.assertTrue(pekerjaan.galat.strip())


def _berkas_sementara(isi: bytes):
    """Menulis isi PDF ke berkas sementara agar dapat dibaca pypdf."""
    import tempfile
    from pathlib import Path

    jalur = Path(tempfile.mkdtemp()) / "sementara.pdf"
    jalur.write_bytes(isi)
    return jalur
