"""
Model konfigurasi alat.

Administrator dapat menonaktifkan alat tertentu atau membatasi ukuran
berkasnya tanpa mengubah kode.
"""

from __future__ import annotations

from django.db import models

from aplikasi.inti.models import ModelPewaktu


class KonfigurasiAlat(ModelPewaktu):
    """
    Pengaturan per alat yang dapat diubah melalui panel administrasi.

    Bila sebuah alat belum memiliki rekaman konfigurasi, nilai bawaan
    dari katalog yang dipakai.
    """

    kode_alat = models.CharField("kode alat", max_length=60, unique=True)
    aktif = models.BooleanField("aktif", default=True)
    batas_ukuran_berkas = models.BigIntegerField(
        "batas ukuran berkas (byte)",
        null=True,
        blank=True,
        help_text="Kosongkan untuk memakai batas global.",
    )
    batas_jumlah_berkas = models.PositiveSmallIntegerField(
        "batas jumlah berkas",
        null=True,
        blank=True,
        help_text="Kosongkan untuk memakai batas dari katalog alat.",
    )
    urutan = models.PositiveSmallIntegerField("urutan tampil", default=100)
    catatan_internal = models.TextField("catatan internal", blank=True)

    class Meta:
        verbose_name = "konfigurasi alat"
        verbose_name_plural = "konfigurasi alat"
        db_table = "konfigurasi_alat"
        ordering = ["urutan", "kode_alat"]

    def __str__(self) -> str:
        status = "aktif" if self.aktif else "nonaktif"
        return f"{self.kode_alat} ({status})"

    @classmethod
    def ambil(cls, kode_alat: str) -> "KonfigurasiAlat | None":
        """Mengambil konfigurasi alat berdasarkan kode."""
        return cls.objects.filter(kode_alat=kode_alat).first()

    @classmethod
    def alat_aktif(cls, kode_alat: str) -> bool:
        """Menandakan apakah sebuah alat diizinkan dipakai."""
        konfigurasi = cls.ambil(kode_alat)
        return konfigurasi.aktif if konfigurasi else True
