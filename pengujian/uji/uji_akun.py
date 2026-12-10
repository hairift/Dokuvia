"""
Pengujian autentikasi dan pengelolaan akun.

Pengujian mencakup pendaftaran, masuk dengan surel maupun nama pengguna,
keluar, alur lupa sandi, serta perubahan sandi. Setiap pengujian memeriksa
perilaku nyata, termasuk bahwa sandi lama benar-benar tidak berlaku lagi.
"""

from __future__ import annotations

import re

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse

Pengguna = get_user_model()

SANDI_KUAT = "MelatiOren2026"


def buat_pengguna(
    surel: str = "arif@contoh.com",
    nama_pengguna: str = "arif",
    sandi: str = SANDI_KUAT,
    **tambahan,
) -> Pengguna:
    """Membuat pengguna uji dengan profil yang sudah siap."""
    return Pengguna.objects.create_user(
        surel=surel,
        nama_pengguna=nama_pengguna,
        nama_lengkap=tambahan.pop("nama_lengkap", "Muhammad Arif Triyana"),
        sandi=sandi,
        setuju_syarat=True,
        **tambahan,
    )


class UjiPendaftaran(TestCase):
    """Menguji alur pendaftaran akun baru."""

    def test_halaman_daftar_dapat_dibuka(self):
        """Halaman pendaftaran harus tampil tanpa galat."""
        tanggapan = self.client.get(reverse("akun:daftar"))
        self.assertEqual(tanggapan.status_code, 200)

    def test_pendaftaran_membuat_pengguna_dan_masuk_otomatis(self):
        """Pendaftaran yang sah harus membuat akun dan langsung masuk."""
        tanggapan = self.client.post(
            reverse("akun:daftar"),
            {
                "nama_lengkap": "Muhammad Arif Triyana",
                "surel": "baru@contoh.com",
                "nama_pengguna": "arifbaru",
                "sandi1": SANDI_KUAT,
                "sandi2": SANDI_KUAT,
                "setuju_syarat": "on",
            },
            follow=True,
        )

        self.assertEqual(tanggapan.status_code, 200)
        self.assertTrue(
            Pengguna.objects.filter(surel="baru@contoh.com").exists(),
            msg="Akun baru tidak terbentuk.",
        )

        pengguna = Pengguna.objects.get(surel="baru@contoh.com")
        self.assertTrue(pengguna.check_password(SANDI_KUAT))

        # Pengguna baru langsung masuk sehingga sesi memiliki identitas.
        self.assertEqual(int(self.client.session["_auth_user_id"]), pengguna.pk)

    def test_sandi_tidak_cocok_ditolak(self):
        """Konfirmasi sandi yang berbeda harus ditolak."""
        tanggapan = self.client.post(
            reverse("akun:daftar"),
            {
                "nama_lengkap": "Arif",
                "surel": "beda@contoh.com",
                "nama_pengguna": "bedasandi",
                "sandi1": SANDI_KUAT,
                "sandi2": "BungaMerah2026",
                "setuju_syarat": "on",
            },
        )

        self.assertEqual(tanggapan.status_code, 200)
        self.assertFalse(Pengguna.objects.filter(surel="beda@contoh.com").exists())

    def test_surel_ganda_ditolak(self):
        """Surel yang sudah terdaftar tidak boleh dipakai lagi."""
        buat_pengguna()

        tanggapan = self.client.post(
            reverse("akun:daftar"),
            {
                "nama_lengkap": "Arif Lain",
                "surel": "arif@contoh.com",
                "nama_pengguna": "ariflain",
                "sandi1": SANDI_KUAT,
                "sandi2": SANDI_KUAT,
                "setuju_syarat": "on",
            },
        )

        self.assertEqual(tanggapan.status_code, 200)
        self.assertEqual(Pengguna.objects.filter(surel="arif@contoh.com").count(), 1)

    def test_syarat_layanan_wajib_disetujui(self):
        """Pendaftaran tanpa menyetujui syarat layanan harus ditolak."""
        tanggapan = self.client.post(
            reverse("akun:daftar"),
            {
                "nama_lengkap": "Arif",
                "surel": "tanpasayarat@contoh.com",
                "nama_pengguna": "tanpasayarat",
                "sandi1": SANDI_KUAT,
                "sandi2": SANDI_KUAT,
            },
        )

        self.assertEqual(tanggapan.status_code, 200)
        self.assertFalse(Pengguna.objects.filter(surel="tanpasayarat@contoh.com").exists())

    def test_sandi_pendek_ditolak(self):
        """Sandi yang kurang dari sepuluh karakter harus ditolak."""
        tanggapan = self.client.post(
            reverse("akun:daftar"),
            {
                "nama_lengkap": "Arif",
                "surel": "pendek@contoh.com",
                "nama_pengguna": "sandipended",
                "sandi1": "pendek1",
                "sandi2": "pendek1",
                "setuju_syarat": "on",
            },
        )

        self.assertEqual(tanggapan.status_code, 200)
        self.assertFalse(Pengguna.objects.filter(surel="pendek@contoh.com").exists())


class UjiMasukDanKeluar(TestCase):
    """Menguji proses masuk dan keluar."""

    def setUp(self):
        self.pengguna = buat_pengguna()

    def test_masuk_dengan_surel(self):
        """Pengguna harus dapat masuk memakai alamat surel."""
        tanggapan = self.client.post(
            reverse("akun:masuk"),
            {"identitas": "arif@contoh.com", "sandi": SANDI_KUAT},
        )

        self.assertEqual(tanggapan.status_code, 302)
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.pengguna.pk)

    def test_masuk_dengan_nama_pengguna(self):
        """Pengguna harus dapat masuk memakai nama pengguna."""
        tanggapan = self.client.post(
            reverse("akun:masuk"),
            {"identitas": "arif", "sandi": SANDI_KUAT},
        )

        self.assertEqual(tanggapan.status_code, 302)
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.pengguna.pk)

    def test_masuk_dengan_sandi_salah_ditolak(self):
        """Sandi yang salah tidak boleh membuat sesi masuk."""
        tanggapan = self.client.post(
            reverse("akun:masuk"),
            {"identitas": "arif@contoh.com", "sandi": "sandi-keliru"},
        )

        self.assertEqual(tanggapan.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_keluar_mengakhiri_sesi(self):
        """Keluar harus menghapus identitas dari sesi."""
        self.client.force_login(self.pengguna)
        self.assertIn("_auth_user_id", self.client.session)

        tanggapan = self.client.post(reverse("akun:keluar"))

        self.assertEqual(tanggapan.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)


class UjiLupaSandi(TestCase):
    """Menguji alur lupa sandi dari pengiriman surel sampai pengaturan ulang."""

    def setUp(self):
        self.pengguna = buat_pengguna()
        self.pengguna.surel_terverifikasi = True
        self.pengguna.save(update_fields=["surel_terverifikasi"])

    def _ambil_token(self) -> str:
        """Mengambil token atur ulang dari surel yang terkirim."""
        self.assertTrue(mail.outbox, msg="Tidak ada surel yang dikirim.")
        isi = mail.outbox[-1].body
        cocok = re.search(r"/atur-ulang-sandi/([A-Za-z0-9_\-]+)/", isi)
        self.assertIsNotNone(cocok, msg=f"Tautan tidak ditemukan pada surel: {isi[:300]}")
        return cocok.group(1)

    def test_permintaan_lupa_sandi_mengirim_surel(self):
        """Permintaan lupa sandi harus mengirim surel berisi tautan."""
        tanggapan = self.client.post(reverse("akun:lupa_sandi"), {"surel": "arif@contoh.com"})

        self.assertEqual(tanggapan.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("atur-ulang-sandi", mail.outbox[0].body)

    def test_surel_tidak_terdaftar_tidak_membocorkan_status_akun(self):
        """Surel yang tidak terdaftar harus dijawab dengan pesan yang sama."""
        tanggapan = self.client.post(
            reverse("akun:lupa_sandi"), {"surel": "tidak-ada@contoh.com"}
        )

        self.assertEqual(tanggapan.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

    def test_atur_ulang_sandi_mengganti_sandi(self):
        """Sandi baru harus berlaku dan sandi lama harus ditolak."""
        self.client.post(reverse("akun:lupa_sandi"), {"surel": "arif@contoh.com"})
        token = self._ambil_token()

        tanggapan = self.client.post(
            reverse("akun:atur_ulang_sandi", kwargs={"token": token}),
            {"sandi1": "KucingHijau2026", "sandi2": "KucingHijau2026"},
        )

        self.assertIn(tanggapan.status_code, (200, 302))
        self.pengguna.refresh_from_db()

        self.assertTrue(self.pengguna.check_password("KucingHijau2026"))
        self.assertFalse(self.pengguna.check_password(SANDI_KUAT))

    def test_token_tidak_dapat_dipakai_dua_kali(self):
        """Token yang sudah dipakai harus ditolak pada percobaan berikutnya."""
        self.client.post(reverse("akun:lupa_sandi"), {"surel": "arif@contoh.com"})
        token = self._ambil_token()

        self.client.post(
            reverse("akun:atur_ulang_sandi", kwargs={"token": token}),
            {"sandi1": "KucingHijau2026", "sandi2": "KucingHijau2026"},
        )

        tanggapan = self.client.post(
            reverse("akun:atur_ulang_sandi", kwargs={"token": token}),
            {"sandi1": "BungaMerah2026", "sandi2": "BungaMerah2026"},
        )

        # Token yang sudah dipakai ditolak dengan halaman penjelasan berkode 400.
        self.assertEqual(tanggapan.status_code, 400)
        self.pengguna.refresh_from_db()
        self.assertFalse(self.pengguna.check_password("BungaMerah2026"))

    def test_token_palsu_ditolak(self):
        """Token yang tidak pernah dibuat harus ditolak."""
        tanggapan = self.client.get(
            reverse("akun:atur_ulang_sandi", kwargs={"token": "token-palsu-sekali"})
        )

        # Token tidak sah dijawab dengan kode 400 beserta halaman penjelasan.
        self.assertEqual(tanggapan.status_code, 400)
        self.assertContains(tanggapan, "tidak berlaku", status_code=400)


class UjiPengaturanAkun(TestCase):
    """Menguji halaman pengaturan akun yang membutuhkan masuk."""

    def setUp(self):
        self.pengguna = buat_pengguna()
        self.client.force_login(self.pengguna)

    def test_halaman_pengaturan_dapat_dibuka(self):
        """Seluruh halaman pengaturan harus dapat dibuka setelah masuk."""
        for nama in (
            "akun:pengaturan_profil",
            "akun:pengaturan_sandi",
            "akun:pengaturan_tampilan",
            "akun:pengaturan_keamanan",
            "akun:pengaturan_privasi",
        ):
            with self.subTest(halaman=nama):
                self.assertEqual(self.client.get(reverse(nama)).status_code, 200)

    def test_pengaturan_tanpa_masuk_diarahkan_ke_halaman_masuk(self):
        """Tamu yang membuka pengaturan harus diarahkan ke halaman masuk."""
        self.client.logout()
        tanggapan = self.client.get(reverse("akun:pengaturan_profil"))

        self.assertEqual(tanggapan.status_code, 302)
        self.assertIn(reverse("akun:masuk"), tanggapan["Location"])

    def test_ubah_profil_menyimpan_nama_tampilan(self):
        """Perubahan nama tampilan harus tersimpan pada profil."""
        tanggapan = self.client.post(
            reverse("akun:pengaturan_profil"),
            {
                "nama_lengkap": "Muhammad Arif Triyana",
                "nama_tampilan": "Arif Triyana",
                "institusi": "Universitas",
                "jabatan": "Mahasiswa",
                "nomor_telepon": "",
                "situs_web": "",
                "zona_waktu": "Asia/Jakarta",
            },
        )

        self.assertIn(tanggapan.status_code, (200, 302))
        profil = self.pengguna.profil
        profil.refresh_from_db()
        self.assertEqual(profil.nama_tampilan, "Arif Triyana")

    def test_ubah_sandi_memerlukan_sandi_lama(self):
        """Sandi tidak boleh berubah bila sandi lama salah."""
        tanggapan = self.client.post(
            reverse("akun:pengaturan_sandi"),
            {
                "sandi_lama": "sandi-keliru",
                "sandi_baru": "KucingHijau2026",
                "sandi_ulang": "KucingHijau2026",
            },
        )

        self.assertEqual(tanggapan.status_code, 200)
        self.pengguna.refresh_from_db()
        self.assertTrue(self.pengguna.check_password(SANDI_KUAT))

    def test_ubah_sandi_dengan_sandi_lama_benar(self):
        """Sandi baru harus berlaku setelah sandi lama dimasukkan dengan benar."""
        tanggapan = self.client.post(
            reverse("akun:pengaturan_sandi"),
            {
                "sandi_lama": SANDI_KUAT,
                "sandi_baru": "KucingHijau2026",
                "sandi_ulang": "KucingHijau2026",
            },
        )

        self.assertIn(tanggapan.status_code, (200, 302))
        self.pengguna.refresh_from_db()
        self.assertTrue(self.pengguna.check_password("KucingHijau2026"))
