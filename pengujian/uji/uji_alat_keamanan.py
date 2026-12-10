"""
Pengujian alat kategori Keamanan Dokumen.

Pengujian enkripsi tidak cukup memeriksa kode status. Berkas hasil dibuka
kembali tanpa sandi untuk memastikan benar-benar terkunci, lalu dibuka
dengan sandi yang benar untuk memastikan isinya tetap utuh. Pengujian
redaksi memastikan teks target benar-benar hilang dari hasil ekstraksi.
"""

from __future__ import annotations

import io

from django.test import TestCase
from pypdf import PdfReader

from aplikasi.pemrosesan.models import StatusPekerjaan
from pengujian.berkas.pembuat import (
    SANDI_SERTIFIKAT_UJI,
    TEKS_JUDUL,
    TEKS_PENANDA,
    buat_pdf,
    buat_sertifikat_p12,
)
from pengujian.uji.alat_bantu import (
    baca_pdf,
    baca_teks,
    berkas_tunggal,
    isi_media,
    jalankan_alat,
    jumlah_halaman,
    teks_pdf,
)

SANDI_UJI = "SandiRahasia123"


class UjiAlatKeamanan(TestCase):
    """Memastikan alat keamanan benar-benar melindungi atau membuka dokumen."""

    def test_kunci_pdf_menghasilkan_berkas_terkunci(self):
        """Berkas hasil harus meminta sandi saat dibuka."""
        pekerjaan = jalankan_alat(
            "kunci-pdf", [("a.pdf", buat_pdf(2))], {"sandi": SANDI_UJI, "izin_cetak": True}
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        jalur = berkas_tunggal(pekerjaan).jalur_lengkap

        pembaca = PdfReader(str(jalur))
        self.assertTrue(pembaca.is_encrypted, msg="Berkas hasil tidak terenkripsi.")

        # Membuka tanpa sandi harus gagal mengembalikan halaman.
        hasil_salah = pembaca.decrypt("sandi-yang-salah")
        self.assertEqual(hasil_salah, 0)

    def test_kunci_pdf_dapat_dibuka_dengan_sandi_benar(self):
        """Sandi yang benar harus membuka dokumen beserta isinya."""
        pekerjaan = jalankan_alat("kunci-pdf", [("a.pdf", buat_pdf(2))], {"sandi": SANDI_UJI})

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        pembaca = PdfReader(str(berkas_tunggal(pekerjaan).jalur_lengkap))
        pembaca.decrypt(SANDI_UJI)

        self.assertEqual(len(pembaca.pages), 2)
        self.assertIn(TEKS_PENANDA, pembaca.pages[0].extract_text() or "")

    def test_buka_kunci_pdf_menghapus_enzim_enkripsi(self):
        """Setelah kunci dibuka, berkas tidak boleh lagi meminta sandi."""
        terkunci = jalankan_alat("kunci-pdf", [("a.pdf", buat_pdf(1))], {"sandi": SANDI_UJI})
        isi_terkunci = isi_media(berkas_tunggal(terkunci))

        terbuka = jalankan_alat(
            "buka-kunci-pdf", [("a.pdf", isi_terkunci)], {"sandi": SANDI_UJI}
        )

        self.assertEqual(terbuka.status, StatusPekerjaan.SELESAI, msg=terbuka.galat)
        hasil = berkas_tunggal(terbuka)
        self.assertFalse(PdfReader(str(hasil.jalur_lengkap)).is_encrypted)
        self.assertIn(TEKS_PENANDA, teks_pdf(hasil))

    def test_buka_kunci_pdf_menolak_sandi_salah(self):
        """Sandi yang salah harus menghasilkan pesan galat yang jelas."""
        terkunci = jalankan_alat("kunci-pdf", [("a.pdf", buat_pdf(1))], {"sandi": SANDI_UJI})
        isi_terkunci = isi_media(berkas_tunggal(terkunci))

        terbuka = jalankan_alat(
            "buka-kunci-pdf", [("a.pdf", isi_terkunci)], {"sandi": "sandi-keliru"}
        )

        self.assertEqual(terbuka.status, StatusPekerjaan.GAGAL)
        self.assertTrue(terbuka.galat.strip())

    def test_enkripsi_pdf_memakai_aes(self):
        """Enkripsi harus menghasilkan berkas yang meminta sandi."""
        pekerjaan = jalankan_alat(
            "enkripsi-pdf",
            [("a.pdf", buat_pdf(1))],
            {"sandi": SANDI_UJI, "algoritme": "aes256"},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        pembaca = PdfReader(str(berkas_tunggal(pekerjaan).jalur_lengkap))
        self.assertTrue(pembaca.is_encrypted)

    def test_atur_izin_pdf_membatasi_pencetakan(self):
        """Izin cetak yang dimatikan harus tercatat pada kamus enkripsi."""
        pekerjaan = jalankan_alat(
            "atur-izin-pdf",
            [("a.pdf", buat_pdf(1))],
            {
                "sandi_pemilik": SANDI_UJI,
                "izin_cetak": False,
                "izin_salin": False,
                "izin_ubah": False,
                "izin_anotasi": False,
            },
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        pembaca = PdfReader(str(berkas_tunggal(pekerjaan).jalur_lengkap))
        self.assertTrue(pembaca.is_encrypted)

        # Bit izin cetak berada pada posisi 3 (nilai 4) di dalam kunci /P.
        izin = int(pembaca.user_access_permissions or 0)
        self.assertFalse(bool(izin & 4), msg="Izin cetak seharusnya dimatikan.")

    def test_redaksi_pdf_menghilangkan_teks_target(self):
        """
        Teks yang diredaksi tidak boleh lagi ditemukan pada hasil.

        Halaman yang diredaksi diubah menjadi gambar, sehingga seluruh teks
        pada halaman itu hilang dari lapisan teks. Karena itu pengujian
        memastikan teks target benar-benar tidak terbaca lagi.
        """
        pekerjaan = jalankan_alat(
            "redaksi-pdf",
            [("a.pdf", buat_pdf(1))],
            {"teks_target": TEKS_PENANDA, "warna": "#000000"},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)
        isi = teks_pdf(hasil)

        self.assertNotIn(TEKS_PENANDA, isi)

        # Halaman berubah menjadi gambar, jadi tidak ada teks tersisa sama sekali.
        self.assertEqual(isi.strip(), "")
        self.assertIn("/XObject", baca_pdf(hasil).pages[0].get("/Resources", {}))

    def test_redaksi_pdf_menolak_teks_tidak_ditemukan(self):
        """Teks target yang tidak ada harus dilaporkan dengan jelas."""
        pekerjaan = jalankan_alat(
            "redaksi-pdf",
            [("a.pdf", buat_pdf(1))],
            {"teks_target": "kalimat-yang-tidak-ada-di-dokumen"},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.GAGAL)
        self.assertTrue(pekerjaan.galat.strip())

    def test_verifikasi_integritas_melaporkan_sidik_sha256(self):
        """Laporan integritas harus memuat sidik SHA-256 yang sebenarnya."""
        import hashlib
        import json

        asal = buat_pdf(1)
        pekerjaan = jalankan_alat("verifikasi-integritas", [("a.pdf", asal)])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        data = json.loads(baca_teks(berkas_tunggal(pekerjaan)))

        sidik = hashlib.sha256(asal).hexdigest()
        self.assertEqual(data["sidik_sha256"], sidik)
        self.assertEqual(data["jumlah_halaman"], 1)
        self.assertTrue(data["temuan"], msg="Laporan tidak memuat butir temuan.")

    def test_bandingkan_pdf_melaporkan_perbedaan(self):
        """Laporan perbandingan harus menyebut perbedaan antar dokumen."""
        kiri = buat_pdf(1, judul="Dokumen Pertama")
        kanan = buat_pdf(1, judul="Dokumen Kedua")

        pekerjaan = jalankan_alat(
            "bandingkan-pdf",
            [("kiri.pdf", kiri), ("kanan.pdf", kanan)],
            {"format_laporan": "teks", "abaikan_spasi": True},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        isi = baca_teks(berkas_tunggal(pekerjaan)).lower()

        self.assertTrue(
            "berbeda" in isi or "perbedaan" in isi,
            msg=f"Laporan tidak menyebut perbedaan: {isi[:200]}",
        )

    def test_bandingkan_pdf_mengenali_dokumen_identik(self):
        """Dokumen yang sama harus dilaporkan tanpa baris yang berbeda."""
        asal = buat_pdf(2)

        pekerjaan = jalankan_alat(
            "bandingkan-pdf",
            [("kiri.pdf", asal), ("kanan.pdf", asal)],
            {"format_laporan": "teks", "abaikan_spasi": True},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        isi = baca_teks(berkas_tunggal(pekerjaan)).lower()

        # Setiap penghitung perbedaan harus bernilai nol.
        for label in ("baris ditambahkan", "baris dihapus", "baris berubah"):
            baris = next(
                (larik for larik in isi.splitlines() if label in larik),
                None,
            )
            with self.subTest(label=label):
                self.assertIsNotNone(baris, msg=f"Label '{label}' tidak ada pada laporan.")
                self.assertTrue(
                    baris.rstrip().endswith(": 0") or baris.rstrip().endswith(":0"),
                    msg=f"Baris '{baris.strip()}' seharusnya bernilai nol.",
                )

    def test_tanda_tangan_visual_mengubah_dokumen(self):
        """Tanda tangan visual harus menambahkan penanda pada halaman."""
        asal = buat_pdf(1)
        pekerjaan = jalankan_alat(
            "tanda-tangan-pdf",
            [("a.pdf", asal)],
            {"jenis": "visual", "nama_penanda_tangan": "Muhammad Arif Triyana"},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)
        hasil = berkas_tunggal(pekerjaan)
        self.assertEqual(jumlah_halaman(hasil), 1)
        self.assertNotEqual(isi_media(hasil), asal)

        # Nama penanda tangan harus tercatat pada isi dokumen hasil.
        self.assertIn("Muhammad Arif Triyana", teks_pdf(hasil))

    def test_tanda_tangan_menolak_sertifikat_tanpa_sandi(self):
        """Jenis sertifikat tanpa berkas sertifikat harus ditolak."""
        pekerjaan = jalankan_alat(
            "tanda-tangan-pdf",
            [("a.pdf", buat_pdf(1))],
            {"jenis": "sertifikat", "sandi_sertifikat": ""},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.GAGAL)
        self.assertTrue(pekerjaan.galat.strip())

    def test_verifikasi_tanda_tangan_menolak_dokumen_tanpa_tanda_tangan(self):
        """Dokumen tanpa tanda tangan harus dilaporkan dengan pesan yang jelas."""
        pekerjaan = jalankan_alat("verifikasi-tanda-tangan", [("a.pdf", buat_pdf(1))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.GAGAL)
        self.assertIn("tanda tangan", pekerjaan.galat.lower())

    def test_tanda_tangan_sertifikat_lalu_verifikasi(self):
        """
        Alur penuh: dokumen ditandatangani dengan sertifikat lalu diverifikasi.

        Pengujian ini membuktikan bahwa penandatanganan PAdES benar-benar
        menghasilkan tanda tangan kriptografis yang dapat diperiksa kembali,
        bukan hanya mengubah tampilan halaman.
        """
        import json

        sertifikat = buat_sertifikat_p12()
        tanda_tangan = jalankan_alat(
            "tanda-tangan-pdf",
            [("a.pdf", buat_pdf(1)), ("sertifikat.p12", sertifikat)],
            {
                "jenis": "sertifikat",
                "sandi_sertifikat": SANDI_SERTIFIKAT_UJI,
                "alasan": "Pengujian otomatis",
            },
        )

        self.assertEqual(tanda_tangan.status, StatusPekerjaan.SELESAI, msg=tanda_tangan.galat)
        tertanda = isi_media(berkas_tunggal(tanda_tangan))

        verifikasi = jalankan_alat("verifikasi-tanda-tangan", [("a.pdf", tertanda)])
        self.assertEqual(verifikasi.status, StatusPekerjaan.SELESAI, msg=verifikasi.galat)

        laporan = json.loads(baca_teks(berkas_tunggal(verifikasi)))
        self.assertEqual(len(laporan["tanda_tangan"]), 1)

        butir = laporan["tanda_tangan"][0]
        self.assertEqual(butir["keutuhan"], "utuh", msg=f"Laporan: {butir}")
        self.assertEqual(butir["penanda_tangan"], "Dokuvia Uji")
        # Sertifikat uji bersifat menandatangani sendiri, jadi tidak terpercaya.
        self.assertFalse(butir["terpercaya"])
        self.assertTrue(butir["waktu"], msg="Waktu penandatanganan tidak tercatat.")

    def test_tanda_tangan_sertifikat_menolak_sandi_salah(self):
        """Sandi sertifikat yang salah harus menghasilkan pesan galat yang jelas."""
        sertifikat = buat_sertifikat_p12()
        pekerjaan = jalankan_alat(
            "tanda-tangan-pdf",
            [("a.pdf", buat_pdf(1)), ("sertifikat.p12", sertifikat)],
            {"jenis": "sertifikat", "sandi_sertifikat": "sandi-keliru"},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.GAGAL)
        self.assertIn("sertifikat", pekerjaan.galat.lower())
