"""
Model dasar yang dipakai bersama oleh seluruh aplikasi Dokuvia.

Berisi kelas abstrak pewaktu, konfigurasi sistem, dan catatan audit.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models


class ModelPewaktu(models.Model):
    """
    Kelas abstrak yang menambahkan kolom waktu pembuatan dan pembaruan.

    Semua model turunan memperoleh jejak waktu secara otomatis tanpa
    perlu mendefinisikan ulang kolomnya.
    """

    dibuat_pada = models.DateTimeField("dibuat pada", auto_now_add=True, db_index=True)
    diperbarui_pada = models.DateTimeField("diperbarui pada", auto_now=True)

    class Meta:
        abstract = True


class KonfigurasiSistem(ModelPewaktu):
    """
    Menyimpan pengaturan aplikasi yang dapat diubah administrator.

    Nilai disimpan sebagai teks dan diubah sesuai tipe saat dibaca
    melalui PengelolaKonfigurasi.
    """

    KATEGORI = [
        ("umum", "Umum"),
        ("unggahan", "Unggahan"),
        ("penyimpanan", "Penyimpanan"),
        ("pemrosesan", "Pemrosesan"),
        ("keamanan", "Keamanan"),
        ("surel", "Surel"),
    ]

    kunci = models.CharField("kunci", max_length=120, unique=True)
    nilai = models.TextField("nilai", blank=True)
    tipe = models.CharField(
        "tipe data",
        max_length=20,
        choices=[
            ("teks", "Teks"),
            ("angka", "Angka"),
            ("boolean", "Boolean"),
            ("json", "JSON"),
        ],
        default="teks",
    )
    kategori = models.CharField("kategori", max_length=20, choices=KATEGORI, default="umum")
    keterangan = models.CharField("keterangan", max_length=255, blank=True)

    class Meta:
        verbose_name = "konfigurasi sistem"
        verbose_name_plural = "konfigurasi sistem"
        db_table = "konfigurasi_sistem"
        ordering = ["kategori", "kunci"]

    def __str__(self) -> str:
        return f"{self.kunci} = {self.nilai}"

    def nilai_terurai(self):
        """Mengubah nilai teks menjadi tipe data sesuai kolom tipe."""
        if self.tipe == "angka":
            try:
                return int(self.nilai)
            except (TypeError, ValueError):
                return 0
        if self.tipe == "boolean":
            return str(self.nilai).strip().lower() in {"1", "true", "ya", "on"}
        if self.tipe == "json":
            import json

            try:
                return json.loads(self.nilai or "null")
            except json.JSONDecodeError:
                return None
        return self.nilai


class CatatanAudit(models.Model):
    """
    Mencatat tindakan penting yang berkaitan dengan keamanan dan data pengguna.

    Catatan audit bersifat hanya tambah dan tidak boleh diubah oleh pengguna biasa.
    """

    JENIS_AKSI = [
        ("masuk", "Masuk"),
        ("masuk_gagal", "Percobaan masuk gagal"),
        ("keluar", "Keluar"),
        ("daftar", "Pendaftaran"),
        ("atur_ulang_sandi", "Atur ulang sandi"),
        ("ubah_sandi", "Ubah sandi"),
        ("unggah", "Unggah berkas"),
        ("pemrosesan", "Pemrosesan dokumen"),
        ("unduh", "Unduh hasil"),
        ("hapus_akun", "Hapus akun"),
        ("admin", "Tindakan administrator"),
        ("keamanan", "Peristiwa keamanan"),
    ]

    waktu = models.DateTimeField("waktu", auto_now_add=True, db_index=True)
    pengguna = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="pengguna",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="catatan_audit",
    )
    jenis_aksi = models.CharField("jenis aksi", max_length=30, choices=JENIS_AKSI, db_index=True)
    objek = models.CharField("objek", max_length=200, blank=True)
    keterangan = models.TextField("keterangan", blank=True)
    alamat_ip = models.GenericIPAddressField("alamat IP", null=True, blank=True)
    agen_pengguna = models.CharField("agen pengguna", max_length=300, blank=True)
    data = models.JSONField("data tambahan", default=dict, blank=True)

    class Meta:
        verbose_name = "catatan audit"
        verbose_name_plural = "catatan audit"
        db_table = "catatan_audit"
        ordering = ["-waktu"]
        indexes = [
            models.Index(fields=["jenis_aksi", "-waktu"], name="idx_audit_aksi_waktu"),
        ]

    def __str__(self) -> str:
        return f"{self.get_jenis_aksi_display()} - {self.waktu:%d/%m/%Y %H:%M}"
