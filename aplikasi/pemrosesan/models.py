"""
Model inti mesin pemrosesan Dokuvia.

Berisi pekerjaan pemrosesan (PekerjaanPemrosesan) dan berkas dokumen
(BerkasDokumen) yang menyimpan metadata serta lokasi fisik berkas.
Biner dokumen tidak disimpan di dalam PostgreSQL.
"""

from __future__ import annotations

import secrets
import uuid
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.db import models
from django.utils import timezone


def buat_token_unduh() -> str:
    """Menghasilkan token unduh acak yang aman."""
    return secrets.token_urlsafe(32)


class StatusPekerjaan(models.TextChoices):
    """Daftar status yang mungkin dimiliki sebuah pekerjaan pemrosesan."""

    MENUNGGU = "menunggu", "Menunggu"
    ANTREAN = "antrean", "Dalam antrean"
    DIPROSES = "diproses", "Sedang diproses"
    SELESAI = "selesai", "Selesai"
    GAGAL = "gagal", "Gagal"
    KEDALUWARSA = "kedaluwarsa", "Kedaluwarsa"
    DIBATALKAN = "dibatalkan", "Dibatalkan"


STATUS_AKHIR = {
    StatusPekerjaan.SELESAI,
    StatusPekerjaan.GAGAL,
    StatusPekerjaan.KEDALUWARSA,
    StatusPekerjaan.DIBATALKAN,
}


class PekerjaanPemrosesan(models.Model):
    """
    Merepresentasikan satu permintaan pemrosesan dokumen.

    Setiap pekerjaan dimiliki oleh pengguna terdaftar atau oleh sesi tamu
    yang diidentifikasi melalui kunci_tamu. Kepemilikan ini diperiksa
    pada setiap akses hasil pemrosesan.
    """

    id = models.UUIDField("ID pekerjaan", primary_key=True, default=uuid.uuid4, editable=False)
    pengguna = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="pengguna",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="pekerjaan",
    )
    kunci_tamu = models.CharField("kunci tamu", max_length=64, blank=True, db_index=True)

    kode_alat = models.CharField("kode alat", max_length=60, db_index=True)
    nama_alat = models.CharField("nama alat", max_length=120)
    kategori_alat = models.CharField("kategori alat", max_length=30, blank=True)

    status = models.CharField(
        "status",
        max_length=20,
        choices=StatusPekerjaan.choices,
        default=StatusPekerjaan.MENUNGGU,
        db_index=True,
    )
    kemajuan = models.PositiveSmallIntegerField("kemajuan", default=0)
    pesan_status = models.CharField("pesan status", max_length=200, blank=True)
    galat = models.TextField("galat", blank=True)
    parameter = models.JSONField("parameter", default=dict, blank=True)

    token_unduh = models.CharField(
        "token unduh", max_length=64, unique=True, default=buat_token_unduh
    )
    nama_keluaran = models.CharField("nama berkas keluaran", max_length=200, blank=True)

    jumlah_halaman_masukan = models.PositiveIntegerField("jumlah halaman masukan", default=0)
    jumlah_halaman_keluaran = models.PositiveIntegerField("jumlah halaman keluaran", default=0)
    ukuran_masukan = models.BigIntegerField("ukuran masukan", default=0)
    ukuran_keluaran = models.BigIntegerField("ukuran keluaran", default=0)

    alamat_ip = models.GenericIPAddressField("alamat IP", null=True, blank=True)

    dibuat_pada = models.DateTimeField("dibuat pada", auto_now_add=True, db_index=True)
    dimulai_pada = models.DateTimeField("dimulai pada", null=True, blank=True)
    selesai_pada = models.DateTimeField("selesai pada", null=True, blank=True)
    kedaluwarsa_pada = models.DateTimeField("kedaluwarsa pada", db_index=True)

    class Meta:
        verbose_name = "pekerjaan pemrosesan"
        verbose_name_plural = "pekerjaan pemrosesan"
        db_table = "pekerjaan_pemrosesan"
        ordering = ["-dibuat_pada"]
        indexes = [
            models.Index(fields=["pengguna", "-dibuat_pada"], name="idx_kerja_pengguna"),
            models.Index(fields=["kunci_tamu", "-dibuat_pada"], name="idx_kerja_tamu"),
            models.Index(fields=["status", "kedaluwarsa_pada"], name="idx_kerja_status_exp"),
        ]

    def __str__(self) -> str:
        return f"{self.nama_alat} - {self.get_status_display()} ({self.id})"

    # ------------------------------------------------------------------
    # Siklus hidup pekerjaan
    # ------------------------------------------------------------------

    def tandai_mulai(self) -> None:
        """Menandai pekerjaan mulai diproses."""
        self.status = StatusPekerjaan.DIPROSES
        self.dimulai_pada = timezone.now()
        self.kemajuan = 1
        self.pesan_status = "Memulai pemrosesan"
        self.save(update_fields=["status", "dimulai_pada", "kemajuan", "pesan_status"])

    def perbarui_kemajuan(self, persen: int, pesan: str = "") -> None:
        """
        Memperbarui kemajuan pemrosesan.

        Parameter:
            persen: Nilai kemajuan antara 0 sampai 100.
            pesan: Keterangan singkat tahap yang sedang berjalan.
        """
        self.kemajuan = max(0, min(100, int(persen)))
        if pesan:
            self.pesan_status = pesan[:200]
        self.save(update_fields=["kemajuan", "pesan_status"])

    def tandai_selesai(
        self, ukuran_keluaran: int = 0, jumlah_halaman: int = 0, pesan: str = ""
    ) -> None:
        """Menandai pekerjaan berhasil diselesaikan."""
        sekarang = timezone.now()
        self.status = StatusPekerjaan.SELESAI
        self.kemajuan = 100
        self.pesan_status = (pesan or "Selesai")[:200]
        self.selesai_pada = sekarang
        self.ukuran_keluaran = ukuran_keluaran
        if jumlah_halaman:
            self.jumlah_halaman_keluaran = jumlah_halaman

        # Hasil untuk tamu disimpan lebih singkat dibanding pengguna terdaftar.
        masa_simpan = (
            settings.MASA_SIMPAN_HASIL_TERDAFTAR_MENIT
            if self.pengguna_id
            else settings.MASA_SIMPAN_DOKUMEN_MENIT
        )
        self.kedaluwarsa_pada = sekarang + timedelta(minutes=masa_simpan)
        self.save(
            update_fields=[
                "status",
                "kemajuan",
                "pesan_status",
                "selesai_pada",
                "ukuran_keluaran",
                "jumlah_halaman_keluaran",
                "kedaluwarsa_pada",
            ]
        )

    def tandai_gagal(self, pesan: str) -> None:
        """Menandai pekerjaan gagal beserta alasannya."""
        self.status = StatusPekerjaan.GAGAL
        self.galat = pesan[:4000]
        self.pesan_status = "Pemrosesan gagal"
        self.selesai_pada = timezone.now()
        self.save(update_fields=["status", "galat", "pesan_status", "selesai_pada"])

    def tandai_kedaluwarsa(self) -> None:
        """Menandai pekerjaan sebagai kedaluwarsa."""
        self.status = StatusPekerjaan.KEDALUWARSA
        self.pesan_status = "Hasil sudah dihapus karena melewati masa simpan"
        self.save(update_fields=["status", "pesan_status"])

    def tandai_dibatalkan(self) -> None:
        """Menandai pekerjaan sebagai dibatalkan oleh pemiliknya."""
        self.status = StatusPekerjaan.DIBATALKAN
        self.pesan_status = "Dibatalkan"
        self.selesai_pada = timezone.now()
        self.save(update_fields=["status", "pesan_status", "selesai_pada"])

    # ------------------------------------------------------------------
    # Status dan akses
    # ------------------------------------------------------------------

    @property
    def sedang_berjalan(self) -> bool:
        """Menandakan apakah pekerjaan masih dalam proses."""
        return self.status not in STATUS_AKHIR

    @property
    def sudah_kedaluwarsa(self) -> bool:
        """Menandakan apakah masa simpan hasil sudah lewat."""
        return self.kedaluwarsa_pada <= timezone.now()

    @property
    def sisa_detik(self) -> int:
        """Sisa waktu sebelum hasil dihapus, dalam detik."""
        selisih = self.kedaluwarsa_pada - timezone.now()
        return max(0, int(selisih.total_seconds()))

    @property
    def sisa_waktu_teks(self) -> str:
        """Sisa waktu dalam bentuk teks singkat berbahasa Indonesia."""
        detik = self.sisa_detik
        if detik <= 0:
            return "Sudah berakhir"
        jam, sisa = divmod(detik, 3600)
        menit, _ = divmod(sisa, 60)
        if jam >= 24:
            hari, jam_sisa = divmod(jam, 24)
            return f"{hari} hari {jam_sisa} jam"
        if jam:
            return f"{jam} jam {menit} menit"
        return f"{menit} menit"

    @property
    def rasio_kompresi(self) -> float | None:
        """Persentase pengurangan ukuran berkas, bila relevan."""
        if not self.ukuran_masukan or not self.ukuran_keluaran:
            return None
        selisih = self.ukuran_masukan - self.ukuran_keluaran
        return round((selisih / self.ukuran_masukan) * 100, 1)

    def boleh_diakses_oleh(self, pengguna=None, kunci_tamu: str = "") -> bool:
        """
        Memeriksa apakah pemohon berhak mengakses pekerjaan ini.

        Pemilik sah adalah pengguna yang membuat pekerjaan atau sesi tamu
        dengan kunci yang sama. Staf tidak otomatis berhak mengunduh isi
        dokumen pengguna.
        """
        if self.pengguna_id:
            return bool(pengguna and pengguna.is_authenticated and pengguna.pk == self.pengguna_id)
        return bool(kunci_tamu) and secrets.compare_digest(self.kunci_tamu, kunci_tamu)

    def ambil_keluaran(self):
        """Mengembalikan kueri berkas keluaran milik pekerjaan ini."""
        return self.berkas.filter(peran=PeranBerkas.KELUARAN)

    def ambil_masukan(self):
        """Mengembalikan kueri berkas masukan milik pekerjaan ini."""
        return self.berkas.filter(peran=PeranBerkas.MASUKAN)


class PeranBerkas(models.TextChoices):
    """Peran sebuah berkas di dalam pekerjaan pemrosesan."""

    MASUKAN = "masukan", "Berkas masukan"
    KELUARAN = "keluaran", "Berkas hasil"


class BerkasDokumen(models.Model):
    """
    Metadata satu berkas dokumen yang terkait dengan sebuah pekerjaan.

    Berkas fisik disimpan pada sistem berkas di bawah MEDIA_ROOT dengan
    nama internal acak, sehingga nama asli dari pengguna tidak pernah
    dipakai langsung sebagai jalur penyimpanan.
    """

    id = models.UUIDField("ID berkas", primary_key=True, default=uuid.uuid4, editable=False)
    pekerjaan = models.ForeignKey(
        PekerjaanPemrosesan,
        verbose_name="pekerjaan",
        on_delete=models.CASCADE,
        related_name="berkas",
    )
    peran = models.CharField(
        "peran", max_length=10, choices=PeranBerkas.choices, default=PeranBerkas.MASUKAN
    )
    nama_asli = models.CharField("nama asli", max_length=255)
    nama_simpanan = models.CharField("nama penyimpanan", max_length=120, unique=True)
    jalur_relatif = models.CharField("jalur relatif", max_length=400)
    ukuran_byte = models.BigIntegerField("ukuran byte", default=0)
    tipe_mime = models.CharField("tipe MIME", max_length=120, blank=True)
    hash_sha256 = models.CharField("sidik SHA-256", max_length=64, blank=True, db_index=True)
    jumlah_halaman = models.PositiveIntegerField("jumlah halaman", default=0)
    urutan = models.PositiveSmallIntegerField("urutan", default=0)
    dibuat_pada = models.DateTimeField("dibuat pada", auto_now_add=True)

    class Meta:
        verbose_name = "berkas dokumen"
        verbose_name_plural = "berkas dokumen"
        db_table = "berkas_dokumen"
        ordering = ["peran", "urutan", "dibuat_pada"]
        indexes = [
            models.Index(fields=["pekerjaan", "peran"], name="idx_berkas_kerja_peran"),
        ]

    def __str__(self) -> str:
        return f"{self.nama_asli} ({self.get_peran_display()})"

    @property
    def jalur_lengkap(self) -> Path:
        """Lokasi fisik berkas pada sistem berkas."""
        return Path(settings.MEDIA_ROOT) / self.jalur_relatif

    @property
    def ada(self) -> bool:
        """Menandakan apakah berkas fisik masih tersedia."""
        return self.jalur_lengkap.is_file()

    @property
    def ekstensi(self) -> str:
        """Ekstensi berkas dalam huruf kecil tanpa titik."""
        return Path(self.nama_asli).suffix.lstrip(".").lower()

    @property
    def ukuran_terbaca(self) -> str:
        """Ukuran berkas dalam format yang mudah dibaca."""
        return format_ukuran(self.ukuran_byte)

    def hapus_berkas_fisik(self) -> None:
        """Menghapus berkas fisik dari penyimpanan bila tersedia."""
        jalur = self.jalur_lengkap
        if jalur.is_file():
            try:
                jalur.unlink()
            except OSError:
                pass


def format_ukuran(ukuran_byte: int) -> str:
    """
    Mengubah ukuran byte menjadi teks yang mudah dibaca.

    Parameter:
        ukuran_byte: Ukuran dalam satuan byte.

    Hasil:
        Teks ukuran, misalnya "1,4 MB".
    """
    if ukuran_byte is None:
        return "0 B"

    satuan = ["B", "KB", "MB", "GB", "TB"]
    nilai = float(ukuran_byte)
    indeks = 0

    while nilai >= 1024 and indeks < len(satuan) - 1:
        nilai /= 1024
        indeks += 1

    if indeks == 0:
        return f"{int(nilai)} {satuan[indeks]}"

    teks_nilai = f"{nilai:.1f}".replace(".", ",")
    return f"{teks_nilai} {satuan[indeks]}"
