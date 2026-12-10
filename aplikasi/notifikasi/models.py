"""Model notifikasi dalam aplikasi."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone


class JenisNotifikasi(models.TextChoices):
    """Tingkat kepentingan sebuah notifikasi."""

    INFO = "info", "Informasi"
    BERHASIL = "berhasil", "Berhasil"
    PERINGATAN = "peringatan", "Peringatan"
    GALAT = "galat", "Galat"


class Notifikasi(models.Model):
    """Pemberitahuan yang ditampilkan kepada pengguna di dalam aplikasi."""

    pengguna = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="pengguna",
        on_delete=models.CASCADE,
        related_name="notifikasi",
    )
    judul = models.CharField("judul", max_length=150)
    pesan = models.TextField("pesan", blank=True)
    jenis = models.CharField(
        "jenis", max_length=20, choices=JenisNotifikasi.choices, default=JenisNotifikasi.INFO
    )
    tautan = models.CharField("tautan", max_length=300, blank=True)
    dibaca_pada = models.DateTimeField("dibaca pada", null=True, blank=True)
    dibuat_pada = models.DateTimeField("dibuat pada", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "notifikasi"
        verbose_name_plural = "notifikasi"
        db_table = "notifikasi"
        ordering = ["-dibuat_pada"]
        indexes = [
            models.Index(fields=["pengguna", "dibaca_pada"], name="idx_notif_pengguna"),
        ]

    def __str__(self) -> str:
        return self.judul

    @property
    def sudah_dibaca(self) -> bool:
        """Menandakan apakah notifikasi sudah dibaca."""
        return self.dibaca_pada is not None

    def tandai_dibaca(self) -> None:
        """Menandai notifikasi sebagai sudah dibaca."""
        if self.dibaca_pada is None:
            self.dibaca_pada = timezone.now()
            self.save(update_fields=["dibaca_pada"])

    @classmethod
    def kirim(cls, pengguna, judul: str, pesan: str = "", jenis: str = "info", tautan: str = ""):
        """Membuat notifikasi baru untuk pengguna."""
        if pengguna is None or not pengguna.is_authenticated:
            return None
        return cls.objects.create(
            pengguna=pengguna, judul=judul[:150], pesan=pesan, jenis=jenis, tautan=tautan
        )
