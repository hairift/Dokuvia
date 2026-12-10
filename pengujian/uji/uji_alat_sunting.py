"""
Pengujian alat kategori Sunting dan Anotasi.

Alat penyuntingan tidak selalu mengubah teks yang dapat diekstrak, karena
banyak penanda ditambahkan sebagai objek vektor atau anotasi. Karena itu
pengujian memeriksa jumlah halaman yang tetap, keabsahan berkas hasil,
perubahan metadata, dan keberadaan anotasi pada struktur PDF.
"""

from __future__ import annotations

from django.test import TestCase

from aplikasi.pemrosesan.models import StatusPekerjaan
from pengujian.berkas.pembuat import TEKS_PENANDA, buat_pdf, buat_png
from pengujian.uji.alat_bantu import (
    baca_pdf,
    berkas_tunggal,
    isi_media,
    jalankan_alat,
    jumlah_halaman,
    teks_pdf,
)


def _jumlah_anotasi(berkas) -> int:
    """Menghitung seluruh anotasi pada semua halaman sebuah berkas hasil."""
    total = 0
    for halaman in baca_pdf(berkas).pages:
        anotasi = halaman.get("/Annots")
        if anotasi:
            total += len(anotasi.get_object())
    return total


class UjiAlatSunting(TestCase):
    """Memastikan alat penyuntingan menghasilkan dokumen yang sah."""

    def test_tambah_teks_mempertahankan_halaman(self):
        """Menambahkan teks tidak boleh mengubah jumlah halaman."""
        pekerjaan = jalankan_alat(
            "tambah-teks",
            [("a.pdf", buat_pdf(2))],
            {"teks": "Catatan tambahan", "posisi": "tengah", "ukuran_font": 16},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(jumlah_halaman(hasil), 2)
        self.assertIn(TEKS_PENANDA, teks_pdf(hasil))

    def test_tambah_bentuk_menghasilkan_berkas_berbeda(self):
        """Menambahkan bentuk harus mengubah isi berkas hasil."""
        asal = buat_pdf(1)
        pekerjaan = jalankan_alat("tambah-bentuk", [("a.pdf", asal)], {"bentuk": "elips"})

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(jumlah_halaman(hasil), 1)
        self.assertNotEqual(isi_media(hasil), asal)

    def test_sorot_teks_membuat_anotasi(self):
        """Penyorotan harus menambahkan anotasi pada halaman."""
        pekerjaan = jalankan_alat(
            "sorot-teks", [("a.pdf", buat_pdf(1))], {"teks": TEKS_PENANDA, "warna": "#FDE047"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertGreater(_jumlah_anotasi(berkas_tunggal(pekerjaan)), 0)

    def test_coret_teks_membuat_anotasi(self):
        """Pencoretan harus menambahkan anotasi pada halaman."""
        pekerjaan = jalankan_alat(
            "coret-teks", [("a.pdf", buat_pdf(1))], {"teks": TEKS_PENANDA}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertGreater(_jumlah_anotasi(berkas_tunggal(pekerjaan)), 0)

    def test_garis_bawah_membuat_anotasi(self):
        """Garis bawah harus menambahkan anotasi pada halaman."""
        pekerjaan = jalankan_alat(
            "garis-bawah", [("a.pdf", buat_pdf(1))], {"teks": TEKS_PENANDA}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertGreater(_jumlah_anotasi(berkas_tunggal(pekerjaan)), 0)

    def test_catatan_lengket_membuat_anotasi(self):
        """Catatan lengket harus menambahkan anotasi pada halaman."""
        pekerjaan = jalankan_alat(
            "catatan-lengket", [("a.pdf", buat_pdf(1))], {"teks": "Perlu ditinjau"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertGreater(_jumlah_anotasi(berkas_tunggal(pekerjaan)), 0)

    def test_komentar_membuat_anotasi(self):
        """Komentar harus menambahkan anotasi pada halaman."""
        pekerjaan = jalankan_alat("komentar", [("a.pdf", buat_pdf(1))], {"teks": "Komentar uji"})

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertGreater(_jumlah_anotasi(berkas_tunggal(pekerjaan)), 0)

    def test_tambah_tautan_membuat_anotasi_tautan(self):
        """Tautan harus menambahkan anotasi berjenis tautan."""
        pekerjaan = jalankan_alat(
            "tambah-tautan",
            [("a.pdf", buat_pdf(1))],
            {"url": "https://dokuvia.app", "halaman": "1"},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        halaman = baca_pdf(berkas_tunggal(pekerjaan)).pages[0]
        anotasi = halaman.get("/Annots")
        self.assertTrue(anotasi, msg="Tautan tidak menambahkan anotasi apa pun.")

        jenis = {
            butir.get_object().get("/Subtype") for butir in anotasi.get_object()
        }
        self.assertIn("/Link", jenis)

    def test_hapus_anotasi_membersihkan_anotasi(self):
        """Setelah anotasi ditambahkan lalu dihapus, halaman harus bersih."""
        pertama = jalankan_alat(
            "sorot-teks", [("a.pdf", buat_pdf(1))], {"teks": TEKS_PENANDA}
        )
        self.assertEqual(pertama.status, StatusPekerjaan.SELESAI, msg=pertama.galat)

        beranotasi = isi_media(berkas_tunggal(pertama))
        self.assertGreater(len(beranotasi), 0)

        kedua = jalankan_alat("hapus-anotasi", [("a.pdf", beranotasi)], {"jenis": "semua"})
        self.assertEqual(kedua.status, StatusPekerjaan.SELESAI, msg=kedua.galat)
        self.assertEqual(_jumlah_anotasi(berkas_tunggal(kedua)), 0)

    def test_sunting_metadata_mengubah_judul(self):
        """Judul pada metadata PDF hasil harus sesuai nilai yang diminta."""
        pekerjaan = jalankan_alat(
            "sunting-metadata",
            [("a.pdf", buat_pdf(1))],
            {"judul": "Judul Baru Dokuvia", "penulis": "Muhammad Arif Triyana"},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        info = baca_pdf(berkas_tunggal(pekerjaan)).metadata

        self.assertEqual(str(info.get("/Title", "")), "Judul Baru Dokuvia")
        self.assertEqual(str(info.get("/Author", "")), "Muhammad Arif Triyana")

    def test_watermark_menghasilkan_berkas_berbeda(self):
        """Watermark harus mengubah isi berkas tanpa mengubah jumlah halaman."""
        asal = buat_pdf(2)
        pekerjaan = jalankan_alat(
            "watermark", [("a.pdf", asal)], {"teks": "RAHASIA", "miring": True}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(jumlah_halaman(hasil), 2)
        self.assertNotEqual(isi_media(hasil), asal)

    def test_nomor_halaman_menambahkan_penanda(self):
        """Penomoran halaman harus menghasilkan berkas yang berubah."""
        asal = buat_pdf(3)
        pekerjaan = jalankan_alat(
            "nomor-halaman", [("a.pdf", asal)], {"format": "angka_total", "posisi": "tengah_bawah"}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(jumlah_halaman(hasil), 3)
        self.assertNotEqual(isi_media(hasil), asal)

    def test_header_footer_menulis_teks_pada_halaman(self):
        """Teks footer harus dapat ditemukan kembali pada hasil."""
        pekerjaan = jalankan_alat(
            "header-footer",
            [("a.pdf", buat_pdf(2))],
            {"teks_header": "Dokuvia", "teks_footer": "Halaman {halaman} dari {total}"},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        isi = teks_pdf(berkas_tunggal(pekerjaan))
        self.assertIn("Dokuvia", isi)

    def test_tambah_gambar_menerima_dua_berkas(self):
        """Alat tambah gambar harus menerima dokumen PDF dan berkas gambar."""
        pekerjaan = jalankan_alat(
            "tambah-gambar",
            [("a.pdf", buat_pdf(1)), ("logo.png", buat_png((200, 200)))],
            {"posisi": "kanan_atas", "lebar": 120, "opasitas": 100},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertEqual(jumlah_halaman(berkas_tunggal(pekerjaan)), 1)

    def test_ratakan_anotasi_menghasilkan_pdf_sah(self):
        """Perataan anotasi harus tetap menghasilkan PDF yang dapat dibuka."""
        pertama = jalankan_alat(
            "sorot-teks", [("a.pdf", buat_pdf(1))], {"teks": TEKS_PENANDA}
        )
        beranotasi = isi_media(berkas_tunggal(pertama))

        kedua = jalankan_alat("ratakan-anotasi", [("a.pdf", beranotasi)])

        self.assertEqual(kedua.status, StatusPekerjaan.SELESAI, msg=kedua.galat)
        self.assertEqual(jumlah_halaman(berkas_tunggal(kedua)), 1)

    def test_buat_formulir_menambahkan_kolom_isian(self):
        """Pembuatan formulir harus menambahkan anotasi kolom isian."""
        pekerjaan = jalankan_alat(
            "buat-formulir",
            [("a.pdf", buat_pdf(1))],
            {
                "nama_kolom": "nama_lengkap",
                "jenis_kolom": "teks",
                "halaman": "1",
                "x": 72,
                "y": 600,
                "lebar": 200,
                "tinggi": 24,
            },
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        self.assertGreater(_jumlah_anotasi(berkas_tunggal(pekerjaan)), 0)

    def test_gambar_bebas_menambahkan_goresan_pada_halaman(self):
        """Goresan bebas harus menghasilkan halaman yang memuat objek gambar tambahan."""
        import json

        coretan = json.dumps(
            {
                "garis": [
                    {
                        "titik": [
                            {"x": 0.1, "y": 0.2},
                            {"x": 0.5, "y": 0.4},
                            {"x": 0.8, "y": 0.3},
                        ]
                    }
                ]
            }
        )

        pekerjaan = jalankan_alat(
            "gambar-bebas",
            [("a.pdf", buat_pdf(1))],
            {"coretan": coretan, "warna": "#ff0000", "tebal_garis": 3},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)

        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(jumlah_halaman(hasil), 1)

        # Goresan digambar sebagai objek vektor di dalam aliran isi halaman,
        # sehingga isi halaman harus bertambah dibandingkan dokumen asli.
        halaman = baca_pdf(hasil).pages[0]
        isi_baru = halaman.get_contents().get_data()

        import io

        from pypdf import PdfReader

        isi_asli = PdfReader(io.BytesIO(buat_pdf(1))).pages[0].get_contents().get_data()

        self.assertGreater(len(isi_baru), len(isi_asli))

    def test_gambar_bebas_menolak_kanvas_kosong(self):
        """Kanvas tanpa goresan harus ditolak dengan pesan yang jelas."""
        import json

        pekerjaan = jalankan_alat(
            "gambar-bebas",
            [("a.pdf", buat_pdf(1))],
            {"coretan": json.dumps({"garis": []})},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.GAGAL)
        self.assertIn("Kanvas kosong", pekerjaan.galat)

    def test_isi_formulir_mengisi_kolom_yang_dibuat(self):
        """Kolom formulir yang dibuat lalu diisi harus menyimpan nilai isian."""
        dibuat = jalankan_alat(
            "buat-formulir",
            [("a.pdf", buat_pdf(1))],
            {
                "nama_kolom": "nama_lengkap",
                "jenis_kolom": "teks",
                "halaman": "1",
                "x": 72,
                "y": 600,
                "lebar": 200,
                "tinggi": 24,
            },
        )
        self.assertEqual(dibuat.status, StatusPekerjaan.SELESAI, msg=dibuat.galat)

        pekerjaan = jalankan_alat(
            "isi-formulir",
            [("a.pdf", isi_media(berkas_tunggal(dibuat)))],
            {"nilai": "nama_lengkap=Budi Santoso"},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)

        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(jumlah_halaman(hasil), 1)

        # Nilai isian tersimpan pada kamus bidang formulir dokumen hasil.
        pembaca = baca_pdf(hasil)
        isian = pembaca.get_fields() or {}
        nilai = [str(bidang.get("/V", "")) for bidang in isian.values()]

        self.assertTrue(
            any("Budi Santoso" in n for n in nilai),
            f"Nilai isian tidak ditemukan pada formulir. Nilai terbaca: {nilai}",
        )
