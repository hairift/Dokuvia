"""
Pengujian keamanan pada tingkat situs.

Mencakup isolasi kepemilikan dokumen antar pengguna dan antar tamu,
perlindungan CSRF, pembatasan laju permintaan, validasi tanda tangan berkas,
serta pemastian bahwa sandi dokumen tidak pernah tercatat pada log.
"""

from __future__ import annotations

import logging
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from aplikasi.pemrosesan.models import (
    BerkasDokumen,
    PekerjaanPemrosesan,
    StatusPekerjaan,
)
from aplikasi.pemrosesan.penyimpanan import simpan_unggahan
from aplikasi.pemrosesan.registri import ambil_alat
from pengujian.berkas.pembuat import buat_pdf
from pengujian.uji.alat_bantu import jalankan_alat

Pengguna = get_user_model()


def buat_pekerjaan(pengguna=None, kunci_tamu: str = "", kode: str = "gabung-pdf"):
    """Membuat pekerjaan pemrosesan sederhana untuk pengujian akses."""
    alat = ambil_alat(kode)
    pekerjaan = PekerjaanPemrosesan.objects.create(
        pengguna=pengguna,
        kunci_tamu="" if pengguna else kunci_tamu,
        kode_alat=alat.kode,
        nama_alat=alat.nama,
        kategori_alat=alat.kategori,
        status=StatusPekerjaan.SELESAI,
        kedaluwarsa_pada=timezone.now() + timedelta(minutes=30),
    )
    simpan_unggahan(SimpleUploadedFile("a.pdf", buat_pdf(1)), pekerjaan, urutan=0)
    return pekerjaan


class UjiIsolasiKepemilikan(TestCase):
    """Memastikan dokumen hanya dapat diakses oleh pemiliknya."""

    def setUp(self):
        self.pemilik = Pengguna.objects.create_user(
            surel="pemilik@contoh.com",
            nama_pengguna="pemilik",
            nama_lengkap="Pemilik Dokumen",
            sandi="MelatiOren2026",
            setuju_syarat=True,
        )
        self.penyusup = Pengguna.objects.create_user(
            surel="penyusup@contoh.com",
            nama_pengguna="penyusup",
            nama_lengkap="Pengguna Lain",
            sandi="BungaMerah2026",
            setuju_syarat=True,
        )
        self.pekerjaan = buat_pekerjaan(pengguna=self.pemilik)

    def test_pemilik_dapat_membuka_status(self):
        """Pemilik sah harus dapat membuka halaman status pekerjaannya."""
        self.client.force_login(self.pemilik)
        tanggapan = self.client.get(
            reverse("pemrosesan:status", kwargs={"pekerjaan_id": self.pekerjaan.id})
        )
        self.assertEqual(tanggapan.status_code, 200)

    def test_pengguna_lain_tidak_dapat_membuka_status(self):
        """Pengguna lain harus menerima 404 agar keberadaan dokumen tidak bocor."""
        self.client.force_login(self.penyusup)
        tanggapan = self.client.get(
            reverse("pemrosesan:status", kwargs={"pekerjaan_id": self.pekerjaan.id})
        )
        self.assertEqual(tanggapan.status_code, 404)

    def test_pengguna_lain_tidak_dapat_mengunduh_berkas(self):
        """Pengguna lain tidak boleh mengunduh berkas hasil milik orang lain."""
        berkas = BerkasDokumen.objects.create(
            pekerjaan=self.pekerjaan,
            nama_asli="hasil.pdf",
            nama_simpanan="uji-unduh-aman.pdf",
            jalur_relatif="uji/uji-unduh-aman.pdf",
            ukuran_byte=10,
        )

        self.client.force_login(self.penyusup)
        tanggapan = self.client.get(
            reverse(
                "pemrosesan:unduh",
                kwargs={"pekerjaan_id": self.pekerjaan.id, "berkas_id": berkas.id},
            )
        )
        self.assertEqual(tanggapan.status_code, 404)

    def test_tamu_tidak_dapat_membuka_pekerjaan_pengguna(self):
        """Sesi tamu tidak boleh membuka pekerjaan milik pengguna terdaftar."""
        tanggapan = self.client.get(
            reverse("pemrosesan:status", kwargs={"pekerjaan_id": self.pekerjaan.id})
        )
        self.assertEqual(tanggapan.status_code, 404)

    def test_pengguna_lain_tidak_dapat_menghapus_pekerjaan(self):
        """Penghapusan pekerjaan orang lain harus ditolak."""
        self.client.force_login(self.penyusup)
        tanggapan = self.client.post(
            reverse("pemrosesan:hapus", kwargs={"pekerjaan_id": self.pekerjaan.id})
        )

        self.assertEqual(tanggapan.status_code, 404)
        self.assertTrue(PekerjaanPemrosesan.objects.filter(pk=self.pekerjaan.pk).exists())

    def test_pemilik_dapat_menghapus_pekerjaannya(self):
        """Pemilik sah harus dapat menghapus pekerjaannya sendiri."""
        self.client.force_login(self.pemilik)
        tanggapan = self.client.post(
            reverse("pemrosesan:hapus", kwargs={"pekerjaan_id": self.pekerjaan.id})
        )

        self.assertEqual(tanggapan.status_code, 302)
        self.assertFalse(PekerjaanPemrosesan.objects.filter(pk=self.pekerjaan.pk).exists())


class UjiIsolasiTamu(TestCase):
    """Memastikan sesi tamu terpisah satu sama lain."""

    def test_setiap_sesi_tamu_mendapat_kunci_berbeda(self):
        """Dua klien berbeda harus memperoleh kunci tamu yang berbeda."""
        klien_satu = Client()
        klien_dua = Client()

        klien_satu.get(reverse("inti:beranda"))
        klien_dua.get(reverse("inti:beranda"))

        kunci_satu = klien_satu.session.get("kunci_tamu", "")
        kunci_dua = klien_dua.session.get("kunci_tamu", "")

        self.assertTrue(kunci_satu)
        self.assertTrue(kunci_dua)
        self.assertNotEqual(kunci_satu, kunci_dua)

    def test_tamu_lain_tidak_dapat_membuka_pekerjaan_tamu(self):
        """Pekerjaan milik satu sesi tamu tidak boleh dibuka sesi tamu lain."""
        pekerjaan = buat_pekerjaan(kunci_tamu="kunci-tamu-pemilik")

        klien_lain = Client()
        klien_lain.get(reverse("inti:beranda"))

        tanggapan = klien_lain.get(
            reverse("pemrosesan:status", kwargs={"pekerjaan_id": pekerjaan.id})
        )
        self.assertEqual(tanggapan.status_code, 404)

    def test_tamu_pemilik_dapat_membuka_pekerjaannya(self):
        """Sesi tamu yang membuat pekerjaan harus dapat membukanya kembali."""
        klien = Client()
        klien.get(reverse("inti:beranda"))
        kunci = klien.session["kunci_tamu"]

        pekerjaan = buat_pekerjaan(kunci_tamu=kunci)

        tanggapan = klien.get(
            reverse("pemrosesan:status", kwargs={"pekerjaan_id": pekerjaan.id})
        )
        self.assertEqual(tanggapan.status_code, 200)


class UjiPerlindunganCsrf(TestCase):
    """Memastikan permintaan yang mengubah data dilindungi CSRF."""

    def setUp(self):
        self.klien = Client(enforce_csrf_checks=True)

    def test_pendaftaran_tanpa_token_csrf_ditolak(self):
        """POST pendaftaran tanpa token CSRF harus ditolak."""
        tanggapan = self.klien.post(
            reverse("akun:daftar"),
            {
                "nama_lengkap": "Arif",
                "surel": "csrf@contoh.com",
                "nama_pengguna": "csrfuji",
                "sandi1": "MelatiOren2026",
                "sandi2": "MelatiOren2026",
                "setuju_syarat": "on",
            },
        )

        self.assertEqual(tanggapan.status_code, 403)
        self.assertFalse(Pengguna.objects.filter(surel="csrf@contoh.com").exists())

    def test_masuk_tanpa_token_csrf_ditolak(self):
        """POST masuk tanpa token CSRF harus ditolak."""
        tanggapan = self.klien.post(
            reverse("akun:masuk"),
            {"identitas": "arif@contoh.com", "sandi": "MelatiOren2026"},
        )
        self.assertEqual(tanggapan.status_code, 403)

    def test_permintaan_get_tidak_memerlukan_token(self):
        """Permintaan GET untuk membaca halaman tidak boleh terhalang CSRF."""
        self.assertEqual(self.klien.get(reverse("akun:daftar")).status_code, 200)


@override_settings(PEMBATAS_LAJU={"masuk": (2, 300), "umum": (240, 60)})
class UjiPembatasLaju(TestCase):
    """Menguji pembatasan laju permintaan pada halaman masuk."""

    def setUp(self):
        from django.core.cache import cache

        cache.clear()

    def test_permintaan_melebihi_batas_ditolak(self):
        """Permintaan masuk yang melebihi batas harus dijawab dengan 429."""
        kode = []
        for _ in range(3):
            tanggapan = self.client.post(
                reverse("akun:masuk"),
                {"identitas": "tidak-ada@contoh.com", "sandi": "salah-sekali"},
            )
            kode.append(tanggapan.status_code)

        self.assertEqual(kode[:2], [200, 200], msg=f"Kode yang diterima: {kode}")
        self.assertEqual(kode[2], 429)

    def test_halaman_galat_429_menjelaskan_masalah(self):
        """Halaman 429 harus menjelaskan bahwa permintaan terlalu sering."""
        for _ in range(3):
            tanggapan = self.client.post(
                reverse("akun:masuk"),
                {"identitas": "tidak-ada@contoh.com", "sandi": "salah-sekali"},
            )

        self.assertEqual(tanggapan.status_code, 429)
        self.assertContains(tanggapan, "Terlalu banyak", status_code=429)


class UjiValidasiBerkasUnggahan(TestCase):
    """Menguji penolakan berkas unggahan yang tidak sah pada lapisan HTTP."""

    def test_berkas_dengan_isi_palsu_ditolak(self):
        """Berkas berekstensi PDF tetapi berisi teks biasa harus ditolak."""
        tanggapan = self.client.post(
            reverse("alat_pdf:detail", kwargs={"kode": "gabung-pdf"}),
            {
                "berkas": SimpleUploadedFile("palsu.pdf", b"ini bukan pdf sama sekali"),
            },
        )

        self.assertEqual(tanggapan.status_code, 200)
        self.assertContains(tanggapan, "PDF", status_code=200)
        self.assertFalse(PekerjaanPemrosesan.objects.exists())

    def test_unggahan_tanpa_berkas_ditolak(self):
        """Pengiriman formulir tanpa berkas harus menampilkan pesan galat."""
        tanggapan = self.client.post(
            reverse("alat_pdf:detail", kwargs={"kode": "gabung-pdf"}), {}
        )

        self.assertEqual(tanggapan.status_code, 200)
        self.assertContains(tanggapan, "Unggah minimal satu berkas", status_code=200)


class UjiKerahasiaanSandiDokumen(TestCase):
    """Memastikan sandi dokumen tidak pernah tersimpan atau tercatat."""

    def test_sandi_dokumen_tidak_muncul_pada_log(self):
        """Sandi dokumen tidak boleh muncul pada catatan log pemrosesan."""
        riwayat_log: list[str] = []

        class PenangkapLog(logging.Handler):
            def emit(self, record):
                riwayat_log.append(record.getMessage())

        penangkap = PenangkapLog()
        pencatat = logging.getLogger("dokuvia")
        pencatat.addHandler(penangkap)

        try:
            pekerjaan = jalankan_alat(
                "kunci-pdf",
                [("a.pdf", buat_pdf(1))],
                {"sandi": "SandiDokumenSangatRahasia"},
            )
        finally:
            pencatat.removeHandler(penangkap)

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)

        gabungan = "\n".join(riwayat_log)
        self.assertNotIn(
            "SandiDokumenSangatRahasia",
            gabungan,
            msg="Sandi dokumen muncul pada log.",
        )

    def test_sandi_dokumen_tidak_tersimpan_pada_basis_data(self):
        """Sandi dokumen tidak boleh tersimpan sebagai bagian parameter pekerjaan."""
        pekerjaan = jalankan_alat(
            "kunci-pdf",
            [("a.pdf", buat_pdf(1))],
            {"sandi": "SandiDokumenSangatRahasia"},
        )

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI, msg=pekerjaan.galat)

        tersimpan = PekerjaanPemrosesan.objects.get(pk=pekerjaan.pk)
        self.assertNotIn(
            "SandiDokumenSangatRahasia",
            str(tersimpan.parameter),
            msg="Sandi dokumen tersimpan pada kolom parameter.",
        )

    def test_halaman_status_tidak_menampilkan_sandi_saat_berjalan(self):
        """
        Halaman status tidak boleh menampilkan sandi meski pekerjaan masih berjalan.

        Nilai rahasia tetap tersedia di basis data selama pemrosesan agar
        layanan dapat memakainya, tetapi tidak pernah dikirim ke peramban.
        """
        pemilik = Pengguna.objects.create_user(
            surel="pemilik2@contoh.com",
            nama_pengguna="pemilik2",
            nama_lengkap="Pemilik Kedua",
            sandi="MelatiOren2026",
            setuju_syarat=True,
        )
        alat = ambil_alat("kunci-pdf")
        pekerjaan = PekerjaanPemrosesan.objects.create(
            pengguna=pemilik,
            kode_alat=alat.kode,
            nama_alat=alat.nama,
            kategori_alat=alat.kategori,
            status=StatusPekerjaan.DIPROSES,
            parameter={"sandi": "SandiDokumenSangatRahasia", "izin_cetak": True},
            kedaluwarsa_pada=timezone.now() + timedelta(minutes=30),
        )

        self.client.force_login(pemilik)
        tanggapan = self.client.get(
            reverse("pemrosesan:status", kwargs={"pekerjaan_id": pekerjaan.id})
        )

        self.assertEqual(tanggapan.status_code, 200)
        self.assertNotIn("SandiDokumenSangatRahasia", tanggapan.content.decode())
        self.assertContains(tanggapan, "izin_cetak", status_code=200)
