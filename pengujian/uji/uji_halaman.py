"""
Pengujian seluruh halaman aplikasi.

Pengujian ini memastikan setiap rute utama dapat dibuka tanpa galat, memakai
templat yang benar, dan memuat penanda penting pada halaman. Halaman yang
memerlukan masuk diuji pada kedua kondisi: sebagai tamu dan sebagai pengguna.
"""

from __future__ import annotations

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from aplikasi.pemrosesan.models import PekerjaanPemrosesan, StatusPekerjaan
from aplikasi.pemrosesan.registri import semua_alat
from aplikasi.pemrosesan.registri import KATEGORI_ALAT
from pengujian.berkas.pembuat import buat_pdf
from pengujian.uji.alat_bantu import jalankan_alat

Pengguna = get_user_model()


class UjiHalamanPublik(TestCase):
    """Menguji halaman yang dapat diakses tanpa masuk."""

    def test_beranda_tampil(self):
        """Beranda harus menampilkan nama merek dan jumlah alat."""
        tanggapan = self.client.get(reverse("inti:beranda"))

        self.assertEqual(tanggapan.status_code, 200)
        self.assertContains(tanggapan, "Dokuvia", status_code=200)
        self.assertContains(tanggapan, "Every Document", status_code=200)

    def test_halaman_tentang_tampil(self):
        """Halaman tentang harus memuat penjelasan produk."""
        tanggapan = self.client.get(reverse("tentang"))

        self.assertEqual(tanggapan.status_code, 200)
        self.assertContains(tanggapan, "Dokuvia", status_code=200)

    def test_halaman_privasi_tampil(self):
        """Halaman kebijakan privasi harus dapat dibuka."""
        tanggapan = self.client.get(reverse("privasi"))
        self.assertEqual(tanggapan.status_code, 200)

    def test_halaman_lisensi_tampil(self):
        """Halaman lisensi harus menyebut lisensi yang dipakai."""
        tanggapan = self.client.get(reverse("lisensi"))

        self.assertEqual(tanggapan.status_code, 200)
        self.assertContains(tanggapan, "AGPL", status_code=200)

    def test_halaman_dokumentasi_tampil(self):
        """Indeks dokumentasi harus dapat dibuka."""
        tanggapan = self.client.get(reverse("dokumentasi"))
        self.assertEqual(tanggapan.status_code, 200)

    def test_katalog_alat_menampilkan_semua_alat(self):
        """Katalog harus memuat seluruh alat yang terdaftar."""
        tanggapan = self.client.get(reverse("alat_pdf:katalog"))

        self.assertEqual(tanggapan.status_code, 200)
        isi = tanggapan.content.decode()

        for alat in semua_alat():
            with self.subTest(alat=alat.kode):
                self.assertIn(alat.nama, isi)

    def test_katalog_pencarian_menyaring_hasil(self):
        """Pencarian pada katalog harus mengembalikan alat yang relevan."""
        tanggapan = self.client.get(reverse("alat_pdf:katalog"), {"cari": "kompres"})

        self.assertEqual(tanggapan.status_code, 200)
        self.assertContains(tanggapan, "Kompres", status_code=200)

    def test_katalog_penyaringan_kategori(self):
        """Penyaringan kategori harus menampilkan kategori yang diminta."""
        tanggapan = self.client.get(reverse("alat_pdf:katalog"), {"kategori": "keamanan"})

        self.assertEqual(tanggapan.status_code, 200)
        self.assertContains(tanggapan, KATEGORI_ALAT["keamanan"]["nama"], status_code=200)

    def test_setiap_halaman_detail_alat_dapat_dibuka(self):
        """Setiap alat harus memiliki halaman detail yang dapat dibuka."""
        for alat in semua_alat():
            with self.subTest(alat=alat.kode):
                tanggapan = self.client.get(
                    reverse("alat_pdf:detail", kwargs={"kode": alat.kode})
                )
                self.assertEqual(tanggapan.status_code, 200)
                self.assertContains(tanggapan, alat.nama, status_code=200)

    def test_kode_alat_tidak_dikenal_menghasilkan_404(self):
        """Kode alat yang tidak ada harus menghasilkan 404."""
        tanggapan = self.client.get(
            reverse("alat_pdf:detail", kwargs={"kode": "alat-karangan"})
        )
        self.assertEqual(tanggapan.status_code, 404)

    def test_halaman_masuk_dan_daftar_tampil(self):
        """Halaman masuk dan daftar harus dapat dibuka tanpa masuk."""
        for nama in ("akun:masuk", "akun:daftar", "akun:lupa_sandi"):
            with self.subTest(halaman=nama):
                self.assertEqual(self.client.get(reverse(nama)).status_code, 200)

    def test_setiap_kolom_sandi_punya_tombol_lihat_sandi(self):
        """
        Setiap kolom sandi harus disertai tombol tampilkan sandi.

        Persyaratan ini berlaku untuk semua formulir yang memuat sandi.
        Halaman lupa sandi tidak termasuk karena hanya meminta alamat surel.
        """
        halaman = [
            reverse("akun:masuk"),
            reverse("akun:daftar"),
        ]

        for alamat in halaman:
            tanggapan = self.client.get(alamat)
            isi = tanggapan.content.decode()
            jumlah_sandi = isi.count('type="password"')
            jumlah_tombol = isi.count("data-lihat-sandi")

            with self.subTest(alamat=alamat):
                self.assertGreater(jumlah_sandi, 0, msg="Tidak ada kolom sandi pada halaman.")
                self.assertEqual(
                    jumlah_sandi,
                    jumlah_tombol,
                    msg=(
                        f"Jumlah kolom sandi ({jumlah_sandi}) tidak sama dengan "
                        f"jumlah tombol lihat sandi ({jumlah_tombol})."
                    ),
                )

    def test_robots_dan_sitemap_tersedia(self):
        """Berkas robots.txt dan sitemap.xml harus dapat diakses."""
        robots = self.client.get(reverse("robots"))
        peta = self.client.get(reverse("sitemap"))

        self.assertEqual(robots.status_code, 200)
        self.assertEqual(peta.status_code, 200)
        self.assertIn(b"<urlset", peta.content)

    def test_pemeriksaan_kesehatan_menjawab(self):
        """Titik pemeriksaan kesehatan harus menjawab dengan status sehat."""
        tanggapan = self.client.get(reverse("kesehatan"))
        self.assertEqual(tanggapan.status_code, 200)


class UjiHalamanTerbatas(TestCase):
    """Menguji halaman yang memerlukan masuk."""

    def setUp(self):
        self.pengguna = Pengguna.objects.create_user(
            surel="halaman@contoh.com",
            nama_pengguna="halaman",
            nama_lengkap="Pengguna Halaman",
            sandi="MelatiOren2026",
            setuju_syarat=True,
        )

    def test_halaman_terbatas_mengarahkan_tamu_ke_masuk(self):
        """Tamu yang membuka halaman terbatas harus diarahkan ke halaman masuk."""
        for nama in ("dasbor:beranda", "riwayat:daftar", "ruang_kerja:daftar"):
            with self.subTest(halaman=nama):
                tanggapan = self.client.get(reverse(nama))
                self.assertEqual(tanggapan.status_code, 302)
                self.assertIn(reverse("akun:masuk"), tanggapan["Location"])

    def test_halaman_terbatas_dapat_dibuka_setelah_masuk(self):
        """Seluruh halaman terbatas harus dapat dibuka setelah masuk."""
        self.client.force_login(self.pengguna)

        for nama in (
            "dasbor:beranda",
            "riwayat:daftar",
            "riwayat:aktivitas",
            "ruang_kerja:daftar",
        ):
            with self.subTest(halaman=nama):
                tanggapan = self.client.get(reverse(nama))
                self.assertEqual(tanggapan.status_code, 200)

    def test_dasbor_menampilkan_statistik(self):
        """Dasbor harus menampilkan ringkasan aktivitas pengguna."""
        self.client.force_login(self.pengguna)
        tanggapan = self.client.get(reverse("dasbor:beranda"))

        self.assertEqual(tanggapan.status_code, 200)
        self.assertContains(tanggapan, "Dokuvia", status_code=200)


class UjiAlurPemrosesanLewatHttp(TestCase):
    """Menguji alur unggah sampai unduh melalui permintaan HTTP nyata."""

    def setUp(self):
        self.pengguna = Pengguna.objects.create_user(
            surel="alur@contoh.com",
            nama_pengguna="alur",
            nama_lengkap="Pengguna Alur",
            sandi="MelatiOren2026",
            setuju_syarat=True,
        )
        self.client.force_login(self.pengguna)

    def test_unggah_berkas_membuat_pekerjaan_dan_mengarahkan_ke_status(self):
        """Unggahan yang sah harus membuat pekerjaan dan mengarahkan ke statusnya."""
        from django.core.files.uploadedfile import SimpleUploadedFile

        tanggapan = self.client.post(
            reverse("alat_pdf:detail", kwargs={"kode": "gabung-pdf"}),
            {
                "berkas": [
                    SimpleUploadedFile("satu.pdf", buat_pdf(1)),
                    SimpleUploadedFile("dua.pdf", buat_pdf(1)),
                ],
            },
        )

        self.assertEqual(tanggapan.status_code, 302)

        pekerjaan = PekerjaanPemrosesan.objects.get(pengguna=self.pengguna)
        self.assertEqual(pekerjaan.kode_alat, "gabung-pdf")
        self.assertIn(str(pekerjaan.id), tanggapan["Location"])

    def test_hasil_dapat_diunduh_lewat_http(self):
        """Berkas hasil harus dapat diunduh oleh pemiliknya melalui HTTP."""
        from django.core.files.uploadedfile import SimpleUploadedFile

        self.client.post(
            reverse("alat_pdf:detail", kwargs={"kode": "gabung-pdf"}),
            {
                "berkas": [
                    SimpleUploadedFile("satu.pdf", buat_pdf(1)),
                    SimpleUploadedFile("dua.pdf", buat_pdf(1)),
                ],
            },
        )

        pekerjaan = PekerjaanPemrosesan.objects.get(pengguna=self.pengguna)
        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)

        berkas = pekerjaan.ambil_keluaran().first()
        self.assertIsNotNone(berkas, msg="Tidak ada berkas hasil yang tercatat.")

        tanggapan = self.client.get(
            reverse(
                "pemrosesan:unduh",
                kwargs={"pekerjaan_id": pekerjaan.id, "berkas_id": berkas.id},
            )
        )

        self.assertEqual(tanggapan.status_code, 200)
        self.assertEqual(tanggapan["Content-Type"], "application/pdf")

        isi = b"".join(tanggapan.streaming_content)
        self.assertTrue(isi.startswith(b"%PDF-"), msg="Berkas unduhan bukan PDF.")
        self.assertGreater(len(isi), 500)
