"""
Model pengguna dan profil untuk Dokuvia.

Model Pengguna memakai surel sebagai identitas masuk utama, dengan
nama pengguna sebagai alternatif. Seluruh kolom memakai penamaan
Indonesia, kecuali kolom yang diwajibkan oleh kerangka kerja Django.
"""

from __future__ import annotations

import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import MinLengthValidator, RegexValidator
from django.db import models
from django.utils import timezone

from aplikasi.inti.models import ModelPewaktu

PILIHAN_TEMA = [
    ("terang", "Terang"),
    ("gelap", "Gelap"),
    ("sistem", "Ikuti sistem"),
]

PILIHAN_BAHASA = [
    ("id", "Bahasa Indonesia"),
    ("en", "English"),
]


class PengelolaPengguna(BaseUserManager):
    """Pengelola kueri dan pembuatan pengguna Dokuvia."""

    use_in_migrations = True

    def _buat_pengguna(self, surel, nama_pengguna, sandi, **kolom_tambahan):
        if not surel:
            raise ValueError("Alamat surel wajib diisi.")
        if not nama_pengguna:
            raise ValueError("Nama pengguna wajib diisi.")

        surel = self.normalize_email(surel).lower()
        pengguna = self.model(surel=surel, nama_pengguna=nama_pengguna, **kolom_tambahan)
        pengguna.set_password(sandi)
        pengguna.save(using=self._db)
        return pengguna

    def create_user(self, surel, nama_pengguna, sandi=None, **kolom_tambahan):
        """Membuat pengguna biasa."""
        kolom_tambahan.setdefault("is_staff", False)
        kolom_tambahan.setdefault("is_superuser", False)
        return self._buat_pengguna(surel, nama_pengguna, sandi, **kolom_tambahan)

    def create_superuser(self, surel, nama_pengguna, sandi=None, **kolom_tambahan):
        """Membuat akun administrator."""
        kolom_tambahan.setdefault("is_staff", True)
        kolom_tambahan.setdefault("is_superuser", True)

        if kolom_tambahan.get("is_staff") is not True:
            raise ValueError("Akun administrator wajib memiliki is_staff bernilai benar.")
        if kolom_tambahan.get("is_superuser") is not True:
            raise ValueError("Akun administrator wajib memiliki is_superuser bernilai benar.")

        return self._buat_pengguna(surel, nama_pengguna, sandi, **kolom_tambahan)

    def aktif(self):
        """Mengembalikan kueri pengguna yang masih aktif."""
        return self.filter(is_active=True)


class Pengguna(AbstractBaseUser, PermissionsMixin):
    """
    Model pengguna utama Dokuvia.

    Surel dipakai sebagai nama masuk utama (USERNAME_FIELD) karena
    lebih mudah diingat dan diverifikasi dibanding nama pengguna.
    """

    surel = models.EmailField(
        "alamat surel",
        unique=True,
        db_index=True,
        error_messages={"unique": "Alamat surel ini sudah terdaftar."},
    )
    nama_pengguna = models.CharField(
        "nama pengguna",
        max_length=40,
        unique=True,
        validators=[
            RegexValidator(
                regex=r"^[a-zA-Z0-9_.]+$",
                message="Nama pengguna hanya boleh berisi huruf, angka, titik, dan garis bawah.",
            ),
            MinLengthValidator(3, "Nama pengguna minimal 3 karakter."),
        ],
        error_messages={"unique": "Nama pengguna ini sudah dipakai."},
    )
    nama_lengkap = models.CharField("nama lengkap", max_length=150)
    is_active = models.BooleanField("aktif", default=True)
    is_staff = models.BooleanField("staf", default=False)
    surel_terverifikasi = models.BooleanField("surel terverifikasi", default=False)
    bahasa = models.CharField("bahasa", max_length=5, choices=PILIHAN_BAHASA, default="id")
    tema = models.CharField("tema", max_length=10, choices=PILIHAN_TEMA, default="sistem")
    setuju_syarat = models.BooleanField("menyetujui syarat layanan", default=False)
    tanggal_gabung = models.DateTimeField("tanggal gabung", default=timezone.now, db_index=True)
    terakhir_masuk = models.DateTimeField("terakhir masuk", null=True, blank=True)

    objects = PengelolaPengguna()

    USERNAME_FIELD = "surel"
    REQUIRED_FIELDS = ["nama_pengguna", "nama_lengkap"]
    EMAIL_FIELD = "surel"

    class Meta:
        verbose_name = "pengguna"
        verbose_name_plural = "pengguna"
        db_table = "pengguna"
        ordering = ["-tanggal_gabung"]

    def __str__(self) -> str:
        return f"{self.nama_lengkap} ({self.surel})"

    def get_full_name(self) -> str:
        """Mengembalikan nama lengkap pengguna."""
        return self.nama_lengkap or self.nama_pengguna

    def get_short_name(self) -> str:
        """Mengembalikan nama panggilan singkat."""
        nama = (self.nama_lengkap or self.nama_pengguna).strip()
        return nama.split(" ")[0] if nama else self.nama_pengguna

    def get_username(self) -> str:
        """Mengembalikan nama pengguna (kontrak kerangka kerja)."""
        return self.nama_pengguna

    @property
    def inisial(self) -> str:
        """Menghasilkan inisial untuk avatar teks."""
        bagian = [potongan for potongan in self.nama_lengkap.split() if potongan]
        if not bagian:
            return self.nama_pengguna[:2].upper()
        if len(bagian) == 1:
            return bagian[0][:2].upper()
        return (bagian[0][0] + bagian[-1][0]).upper()

    @property
    def nama_tampilan(self) -> str:
        """Nama yang ditampilkan pada antarmuka."""
        return self.nama_lengkap or self.nama_pengguna

    def catat_masuk(self) -> None:
        """Memperbarui waktu masuk terakhir."""
        self.terakhir_masuk = timezone.now()
        self.save(update_fields=["terakhir_masuk"])

    def ambil_profil(self) -> "ProfilPengguna":
        """Mengembalikan profil pengguna, membuat bila belum tersedia."""
        profil, _ = ProfilPengguna.objects.get_or_create(pengguna=self)
        return profil


class ProfilPengguna(ModelPewaktu):
    """Data tambahan pengguna yang tidak berkaitan langsung dengan autentikasi."""

    pengguna = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name="pengguna",
        on_delete=models.CASCADE,
        related_name="profil",
        primary_key=True,
    )
    nama_tampilan = models.CharField("nama tampilan", max_length=150, blank=True)
    institusi = models.CharField("institusi atau perusahaan", max_length=150, blank=True)
    jabatan = models.CharField("jabatan", max_length=120, blank=True)
    nomor_telepon = models.CharField("nomor telepon", max_length=30, blank=True)
    situs_web = models.URLField("situs web", max_length=255, blank=True)
    avatar = models.ImageField("avatar", upload_to="avatar/%Y/%m/", blank=True, null=True)
    zona_waktu = models.CharField("zona waktu", max_length=64, default="Asia/Jakarta")
    notifikasi_surel = models.BooleanField("notifikasi melalui surel", default=True)
    simpan_riwayat = models.BooleanField("simpan riwayat pemrosesan", default=True)
    masa_simpan_hasil_jam = models.PositiveIntegerField(
        "masa simpan hasil (jam)",
        default=168,
        help_text="Rentang 1 sampai 720 jam. Hasil akan dihapus otomatis setelah masa ini.",
    )

    class Meta:
        verbose_name = "profil pengguna"
        verbose_name_plural = "profil pengguna"
        db_table = "profil_pengguna"

    def __str__(self) -> str:
        return f"Profil {self.pengguna.nama_pengguna}"


class TokenAturUlangSandi(models.Model):
    """
    Token sekali pakai untuk mengatur ulang sandi.

    Nilai token asli tidak pernah disimpan. Yang tersimpan hanya
    sidik SHA-256 agar basis data yang bocor tidak dapat dipakai
    untuk mengambil alih akun.
    """

    pengguna = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="pengguna",
        on_delete=models.CASCADE,
        related_name="token_atur_ulang",
    )
    sidik_token = models.CharField("sidik token", max_length=64, unique=True)
    dibuat_pada = models.DateTimeField("dibuat pada", auto_now_add=True)
    kedaluwarsa_pada = models.DateTimeField("kedaluwarsa pada")
    digunakan_pada = models.DateTimeField("digunakan pada", null=True, blank=True)
    alamat_ip = models.GenericIPAddressField("alamat IP", null=True, blank=True)

    class Meta:
        verbose_name = "token atur ulang sandi"
        verbose_name_plural = "token atur ulang sandi"
        db_table = "token_atur_ulang_sandi"
        ordering = ["-dibuat_pada"]

    def __str__(self) -> str:
        return f"Token {self.pengguna.nama_pengguna} ({self.dibuat_pada:%d/%m/%Y %H:%M})"

    @classmethod
    def terbitkan(cls, pengguna, alamat_ip=None) -> tuple["TokenAturUlangSandi", str]:
        """
        Menerbitkan token baru dan mengembalikan pasangan model dan token asli.

        Token lama yang belum dipakai otomatis dibatalkan agar hanya ada
        satu tautan aktif pada satu waktu.
        """
        cls.objects.filter(pengguna=pengguna, digunakan_pada__isnull=True).delete()

        token_asli = secrets.token_urlsafe(40)
        masa_berlaku = timedelta(seconds=settings.MASA_BERLAKU_ATUR_ULANG_SANDI)

        token = cls.objects.create(
            pengguna=pengguna,
            sidik_token=cls.sidik(token_asli),
            kedaluwarsa_pada=timezone.now() + masa_berlaku,
            alamat_ip=alamat_ip,
        )
        return token, token_asli

    @staticmethod
    def sidik(token_asli: str) -> str:
        """Menghitung sidik SHA-256 dari token asli."""
        import hashlib

        return hashlib.sha256(token_asli.encode("utf-8")).hexdigest()

    @property
    def masih_berlaku(self) -> bool:
        """Menandakan apakah token masih dapat dipakai."""
        return self.digunakan_pada is None and self.kedaluwarsa_pada > timezone.now()

    def tandai_digunakan(self) -> None:
        """Menandai token sebagai sudah dipakai."""
        self.digunakan_pada = timezone.now()
        self.save(update_fields=["digunakan_pada"])


class TokenVerifikasiSurel(models.Model):
    """Token sekali pakai untuk memverifikasi alamat surel pengguna."""

    pengguna = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="pengguna",
        on_delete=models.CASCADE,
        related_name="token_verifikasi",
    )
    sidik_token = models.CharField("sidik token", max_length=64, unique=True)
    dibuat_pada = models.DateTimeField("dibuat pada", auto_now_add=True)
    kedaluwarsa_pada = models.DateTimeField("kedaluwarsa pada")
    digunakan_pada = models.DateTimeField("digunakan pada", null=True, blank=True)

    class Meta:
        verbose_name = "token verifikasi surel"
        verbose_name_plural = "token verifikasi surel"
        db_table = "token_verifikasi_surel"
        ordering = ["-dibuat_pada"]

    def __str__(self) -> str:
        return f"Verifikasi {self.pengguna.nama_pengguna}"

    @classmethod
    def terbitkan(cls, pengguna) -> tuple["TokenVerifikasiSurel", str]:
        """Menerbitkan token verifikasi baru."""
        cls.objects.filter(pengguna=pengguna, digunakan_pada__isnull=True).delete()

        token_asli = secrets.token_urlsafe(40)
        masa_berlaku = timedelta(seconds=settings.MASA_BERLAKU_VERIFIKASI_SUREL)

        token = cls.objects.create(
            pengguna=pengguna,
            sidik_token=TokenAturUlangSandi.sidik(token_asli),
            kedaluwarsa_pada=timezone.now() + masa_berlaku,
        )
        return token, token_asli

    @property
    def masih_berlaku(self) -> bool:
        """Menandakan apakah token masih dapat dipakai."""
        return self.digunakan_pada is None and self.kedaluwarsa_pada > timezone.now()


class SesiPengguna(models.Model):
    """
    Mencatat sesi aktif pengguna agar dapat ditinjau dan dicabut.

    Data ini melengkapi tabel sesi bawaan Django dengan informasi
    perangkat tanpa menyimpan isi sesi.
    """

    pengguna = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="pengguna",
        on_delete=models.CASCADE,
        related_name="sesi_aktif",
    )
    kunci_sesi = models.CharField("kunci sesi", max_length=64, unique=True)
    alamat_ip = models.GenericIPAddressField("alamat IP", null=True, blank=True)
    agen_pengguna = models.CharField("agen pengguna", max_length=300, blank=True)
    perangkat = models.CharField("perangkat", max_length=80, blank=True)
    dibuat_pada = models.DateTimeField("dibuat pada", auto_now_add=True)
    terakhir_aktif = models.DateTimeField("terakhir aktif", auto_now=True)
    dicabut_pada = models.DateTimeField("dicabut pada", null=True, blank=True)

    class Meta:
        verbose_name = "sesi pengguna"
        verbose_name_plural = "sesi pengguna"
        db_table = "sesi_pengguna"
        ordering = ["-terakhir_aktif"]

    def __str__(self) -> str:
        return f"Sesi {self.pengguna.nama_pengguna} - {self.perangkat or 'Perangkat tidak dikenal'}"

    @property
    def aktif(self) -> bool:
        """Menandakan apakah sesi masih aktif."""
        return self.dicabut_pada is None
