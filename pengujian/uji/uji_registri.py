"""
Pengujian integritas registri alat.

Registri adalah satu sumber kebenaran untuk katalog, formulir, validasi, dan
pemanggilan layanan. Bila registri tidak konsisten, antarmuka dan mesin
pemrosesan akan menyimpang. Pengujian ini menjaga agar setiap alat selalu
memiliki layanan, kategori yang sah, dan parameter yang masuk akal.
"""

from __future__ import annotations

from django.test import SimpleTestCase

from aplikasi.pemrosesan.registri import (
    JENIS_MASUKAN,
    KATEGORI_ALAT,
    URUTAN_KATEGORI,
    ambil_alat,
    ambil_layanan,
    kode_alat_terdaftar,
    periksa_kelengkapan,
    semua_alat,
)


class UjiRegistriAlat(SimpleTestCase):
    """Memastikan registri alat konsisten dan lengkap."""

    def test_setiap_alat_memiliki_layanan(self):
        """Setiap alat yang terdaftar harus punya fungsi layanan."""
        laporan = periksa_kelengkapan()
        self.assertEqual(
            laporan["alat_tanpa_layanan"],
            [],
            msg=f"Alat tanpa layanan: {laporan['alat_tanpa_layanan']}",
        )

    def test_setiap_layanan_memiliki_alat(self):
        """Tidak boleh ada fungsi layanan yang tidak dipakai alat mana pun."""
        laporan = periksa_kelengkapan()
        self.assertEqual(
            laporan["layanan_tanpa_alat"],
            [],
            msg=f"Layanan tanpa alat: {laporan['layanan_tanpa_alat']}",
        )

    def test_jumlah_alat_mencapai_target(self):
        """Katalog harus memuat sedikitnya 80 alat sesuai spesifikasi."""
        self.assertGreaterEqual(len(semua_alat()), 80)

    def test_kode_alat_unik(self):
        """Kode alat tidak boleh berulang."""
        kode = list(kode_alat_terdaftar())
        self.assertEqual(len(kode), len(set(kode)), msg="Terdapat kode alat berulang.")

    def test_kategori_alat_sah(self):
        """Setiap alat memakai kategori yang terdaftar."""
        for alat in semua_alat():
            with self.subTest(alat=alat.kode):
                self.assertIn(alat.kategori, KATEGORI_ALAT)

    def test_ketujuh_kategori_terisi(self):
        """Seluruh kategori pada URUTAN_KATEGORI harus memiliki alat."""
        terpakai = {alat.kategori for alat in semua_alat()}
        for kategori in URUTAN_KATEGORI:
            with self.subTest(kategori=kategori):
                self.assertIn(kategori, terpakai)

    def test_jenis_masukan_dikenal(self):
        """Jenis masukan setiap alat harus terdaftar pada JENIS_MASUKAN."""
        for alat in semua_alat():
            for jenis in alat.masukan:
                with self.subTest(alat=alat.kode, jenis=jenis):
                    self.assertIn(jenis, JENIS_MASUKAN)

    def test_batas_berkas_masuk_akal(self):
        """Jumlah berkas minimal tidak boleh melebihi maksimal."""
        for alat in semua_alat():
            with self.subTest(alat=alat.kode):
                self.assertGreaterEqual(alat.minimal_berkas, 1)
                self.assertGreaterEqual(alat.maksimal_berkas, alat.minimal_berkas)

    def test_parameter_pilihan_punya_opsi(self):
        """Parameter berjenis pilihan wajib memiliki daftar opsi."""
        for alat in semua_alat():
            for parameter in alat.parameter:
                if parameter.jenis == "pilihan":
                    with self.subTest(alat=alat.kode, parameter=parameter.nama):
                        self.assertTrue(
                            parameter.pilihan,
                            msg=f"Parameter '{parameter.nama}' berjenis pilihan tanpa opsi.",
                        )

    def test_parameter_angka_punya_batas(self):
        """Parameter berjenis angka sebaiknya memiliki batas bawah."""
        for alat in semua_alat():
            for parameter in alat.parameter:
                if parameter.jenis == "angka":
                    with self.subTest(alat=alat.kode, parameter=parameter.nama):
                        self.assertIsNotNone(
                            parameter.minimum,
                            msg=f"Parameter '{parameter.nama}' tanpa batas bawah.",
                        )

    def test_nama_parameter_unik_dalam_alat(self):
        """Satu alat tidak boleh memiliki dua parameter bernama sama."""
        for alat in semua_alat():
            nama = [parameter.nama for parameter in alat.parameter]
            with self.subTest(alat=alat.kode):
                self.assertEqual(len(nama), len(set(nama)))

    def test_ringkasan_dan_nama_terisi(self):
        """Setiap alat harus memiliki nama dan ringkasan yang dapat dibaca."""
        for alat in semua_alat():
            with self.subTest(alat=alat.kode):
                self.assertTrue(alat.nama.strip())
                self.assertTrue(alat.ringkasan.strip())
                self.assertGreater(len(alat.ringkasan), 15)

    def test_tidak_memakai_tanda_pisah_panjang(self):
        """Seluruh teks pada registri bebas dari karakter tanda pisah panjang."""
        for alat in semua_alat():
            teks = " ".join(
                [
                    alat.nama,
                    alat.ringkasan,
                    alat.catatan,
                    alat.contoh,
                    *(parameter.label for parameter in alat.parameter),
                    *(parameter.bantuan for parameter in alat.parameter),
                ]
            )
            with self.subTest(alat=alat.kode):
                self.assertNotIn("\u2014", teks)

    def test_ambil_alat_dan_layanan_konsisten(self):
        """Fungsi pengambil harus mengembalikan hasil yang sama untuk kode yang sama."""
        for kode in kode_alat_terdaftar():
            with self.subTest(kode=kode):
                self.assertIsNotNone(ambil_alat(kode))
                self.assertIsNotNone(ambil_layanan(kode))
                self.assertEqual(ambil_alat(kode).kode, kode)

    def test_kode_tidak_dikenal_mengembalikan_nihil(self):
        """Kode alat yang tidak ada harus mengembalikan None, bukan galat."""
        self.assertIsNone(ambil_alat("alat-yang-tidak-ada"))
        self.assertIsNone(ambil_layanan("alat-yang-tidak-ada"))
