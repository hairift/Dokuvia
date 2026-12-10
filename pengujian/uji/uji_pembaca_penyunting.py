"""
Pengujian pembaca dan penyunting PDF.

Kedua antarmuka ini bergantung pada JavaScript, sehingga pengujian memeriksa
titik akhir data yang dipanggil peramban (gambar halaman, pencarian teks,
informasi dokumen) serta titik akhir penerapan suntingan. Dengan begitu
kebenaran data yang disajikan kepada peramban tetap terbukti.
"""

from __future__ import annotations

import json

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from aplikasi.pemrosesan.models import BerkasDokumen, StatusPekerjaan
from pengujian.berkas.pembuat import TEKS_JUDUL, TEKS_PENANDA, buat_pdf
from pengujian.uji.alat_bantu import berkas_tunggal, jalankan_alat

Pengguna = get_user_model()


class DasarPembaca(TestCase):
    """Menyiapkan berkas PDF hasil pemrosesan untuk diuji."""

    def setUp(self):
        self.pengguna = Pengguna.objects.create_user(
            surel="pembaca@contoh.com",
            nama_pengguna="pembaca",
            nama_lengkap="Pengguna Pembaca",
            sandi="MelatiOren2026",
            setuju_syarat=True,
        )
        self.client.force_login(self.pengguna)

        pekerjaan = jalankan_alat(
            "gabung-pdf",
            [("satu.pdf", buat_pdf(2)), ("dua.pdf", buat_pdf(1))],
            pengguna=self.pengguna,
        )
        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)

        self.berkas = berkas_tunggal(pekerjaan)
        self.jumlah_halaman = 3


class UjiPembaca(DasarPembaca):
    """Menguji antarmuka pembaca PDF."""

    def test_halaman_pembaca_tampil(self):
        """Halaman pembaca harus memuat judul berkas dan kendali halaman."""
        tanggapan = self.client.get(
            reverse("pembaca:baca", kwargs={"berkas_id": self.berkas.id})
        )

        self.assertEqual(tanggapan.status_code, 200)
        self.assertContains(tanggapan, self.berkas.nama_asli, status_code=200)
        self.assertContains(tanggapan, "pembaca.js", status_code=200)

    def test_gambar_halaman_dikirim_sebagai_png(self):
        """Titik akhir gambar halaman harus mengirim PNG yang sah."""
        tanggapan = self.client.get(
            reverse(
                "pembaca:gambar_halaman",
                kwargs={"berkas_id": self.berkas.id, "nomor": 1},
            )
        )

        self.assertEqual(tanggapan.status_code, 200)
        self.assertEqual(tanggapan["Content-Type"], "image/png")

        isi = b"".join(tanggapan.streaming_content)
        self.assertTrue(isi.startswith(b"\x89PNG\r\n\x1a\n"), msg="Berkas bukan PNG.")
        self.assertGreater(len(isi), 1000)

    def test_gambar_halaman_di_luar_rentang_menghasilkan_404(self):
        """Nomor halaman yang tidak ada harus menghasilkan 404."""
        tanggapan = self.client.get(
            reverse(
                "pembaca:gambar_halaman",
                kwargs={"berkas_id": self.berkas.id, "nomor": 99},
            )
        )
        self.assertEqual(tanggapan.status_code, 404)

    def test_pencarian_teks_mengirim_seluruh_teks_halaman(self):
        """
        Titik akhir pencarian mengirim teks setiap halaman.

        Penyaringan kata kunci dilakukan di peramban, sehingga pengujian
        memastikan teks yang dikirim memang memuat kata yang dicari.
        """
        tanggapan = self.client.get(
            reverse("pembaca:teks_dokumen", kwargs={"berkas_id": self.berkas.id})
        )

        self.assertEqual(tanggapan.status_code, 200)
        data = json.loads(tanggapan.content)

        self.assertEqual(data["berkas"], self.berkas.nama_asli)
        self.assertEqual(len(data["halaman"]), self.jumlah_halaman)

        gabungan = " ".join(butir["teks"] for butir in data["halaman"])
        self.assertIn("RAHASIA", gabungan)

    def test_pencarian_teks_tidak_menemukan_kata_asing(self):
        """Kata yang tidak ada pada dokumen tidak boleh muncul pada teks halaman."""
        tanggapan = self.client.get(
            reverse("pembaca:teks_dokumen", kwargs={"berkas_id": self.berkas.id})
        )

        self.assertEqual(tanggapan.status_code, 200)
        data = json.loads(tanggapan.content)

        gabungan = " ".join(butir["teks"] for butir in data["halaman"]).lower()
        self.assertNotIn("katayangtidakada", gabungan)

    def test_informasi_dokumen_memuat_jumlah_halaman(self):
        """Titik akhir informasi harus melaporkan jumlah halaman yang benar."""
        tanggapan = self.client.get(
            reverse("pembaca:info_dokumen", kwargs={"berkas_id": self.berkas.id})
        )

        self.assertEqual(tanggapan.status_code, 200)
        data = json.loads(tanggapan.content)
        self.assertEqual(data["jumlah_halaman"], self.jumlah_halaman)

    def test_pembaca_menolak_berkas_bukan_pdf(self):
        """Berkas non PDF harus ditolak oleh pembaca."""
        berkas_lain = BerkasDokumen.objects.create(
            pekerjaan=self.berkas.pekerjaan,
            nama_asli="catatan.txt",
            nama_simpanan="uji-catatan-bukan-pdf.txt",
            jalur_relatif="uji/uji-catatan-bukan-pdf.txt",
            ukuran_byte=5,
        )

        tanggapan = self.client.get(
            reverse("pembaca:baca", kwargs={"berkas_id": berkas_lain.id})
        )
        self.assertEqual(tanggapan.status_code, 404)


class UjiPenyunting(DasarPembaca):
    """Menguji antarmuka penyunting PDF."""

    def test_halaman_penyunting_tampil(self):
        """Halaman penyunting harus memuat kanvas dan berkas penyunting."""
        tanggapan = self.client.get(
            reverse("penyunting:sunting", kwargs={"berkas_id": self.berkas.id})
        )

        self.assertEqual(tanggapan.status_code, 200)
        self.assertContains(tanggapan, "penyunting.js", status_code=200)
        self.assertContains(tanggapan, "data-terapkan", status_code=200)

    def test_suntingan_kosong_ditolak(self):
        """Permintaan tanpa suntingan harus ditolak dengan kode 400."""
        tanggapan = self.client.post(
            reverse("penyunting:terapkan", kwargs={"berkas_id": self.berkas.id}),
            {"suntingan": "[]"},
        )

        self.assertEqual(tanggapan.status_code, 400)
        self.assertIn("galat", json.loads(tanggapan.content))

    def test_suntingan_tidak_sah_ditolak(self):
        """Jenis suntingan yang tidak dikenal harus diabaikan seluruhnya."""
        tanggapan = self.client.post(
            reverse("penyunting:terapkan", kwargs={"berkas_id": self.berkas.id}),
            {"suntingan": json.dumps([{"jenis": "hapus-semua-halaman"}])},
        )

        self.assertEqual(tanggapan.status_code, 400)

    def test_suntingan_sah_membuat_pekerjaan_baru(self):
        """Suntingan yang sah harus membuat pekerjaan pemrosesan baru."""
        from aplikasi.pemrosesan.models import PekerjaanPemrosesan

        jumlah_awal = PekerjaanPemrosesan.objects.count()

        tanggapan = self.client.post(
            reverse("penyunting:terapkan", kwargs={"berkas_id": self.berkas.id}),
            {
                "suntingan": json.dumps(
                    [
                        {
                            "jenis": "teks",
                            "halaman": 1,
                            "x": 0.1,
                            "y": 0.1,
                            "lebar": 0.4,
                            "tinggi": 0.06,
                            "teks": "Catatan penyunting",
                            "warna": "#111827",
                            "ukuran_font": 16,
                        },
                        {
                            "jenis": "kotak",
                            "halaman": 1,
                            "x": 0.1,
                            "y": 0.3,
                            "lebar": 0.3,
                            "tinggi": 0.1,
                            "warna": "#3B82F6",
                            "tebal": 2,
                        },
                    ]
                )
            },
        )

        self.assertEqual(tanggapan.status_code, 200)
        data = json.loads(tanggapan.content)

        self.assertEqual(data["jumlah_suntingan"], 2)
        self.assertEqual(PekerjaanPemrosesan.objects.count(), jumlah_awal + 1)

    def test_suntingan_menghasilkan_dokumen_berisi_teks_baru(self):
        """Dokumen hasil penyuntingan harus memuat teks yang ditambahkan."""
        tanggapan = self.client.post(
            reverse("penyunting:terapkan", kwargs={"berkas_id": self.berkas.id}),
            {
                "suntingan": json.dumps(
                    [
                        {
                            "jenis": "teks",
                            "halaman": 1,
                            "x": 0.12,
                            "y": 0.12,
                            "lebar": 0.5,
                            "tinggi": 0.06,
                            "teks": "TeksPenyuntingDokuvia",
                            "warna": "#111827",
                            "ukuran_font": 18,
                        }
                    ]
                )
            },
        )

        self.assertEqual(tanggapan.status_code, 200)
        data = json.loads(tanggapan.content)

        from aplikasi.pemrosesan.models import PekerjaanPemrosesan

        pekerjaan = PekerjaanPemrosesan.objects.get(pk=data["pekerjaan"])
        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)

        hasil = berkas_tunggal(pekerjaan)
        from pengujian.uji.alat_bantu import teks_pdf

        isi = teks_pdf(hasil)
        self.assertIn("TeksPenyuntingDokuvia", isi)
        # Isi dokumen asal harus tetap ada setelah penyuntingan.
        self.assertIn(TEKS_PENANDA, isi)

    def test_penyunting_menolak_berkas_orang_lain(self):
        """Penyunting tidak boleh membuka berkas milik pengguna lain."""
        lain = Pengguna.objects.create_user(
            surel="lain@contoh.com",
            nama_pengguna="lain",
            nama_lengkap="Pengguna Lain",
            sandi="BungaMerah2026",
            setuju_syarat=True,
        )
        self.client.force_login(lain)

        tanggapan = self.client.get(
            reverse("penyunting:sunting", kwargs={"berkas_id": self.berkas.id})
        )
        self.assertEqual(tanggapan.status_code, 404)
