"""
Model ruang kerja.

Menyimpan dokumen yang sengaja disimpan pengguna agar dapat dipakai
kembali pada pemrosesan berikutnya.
"""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models

from aplikasi.inti.models import ModelPewaktu


class DokumenRuangKerja(ModelPewaktu):
    """
    Dokumen yang disimpan pengguna pada ruang kerja pribadi.

    Berkas fisik tetap berada pada penyimpanan media dan tunduk pada
    kebijakan masa simpan.
    """

    id = models.UUIDField("ID dokumen", primary_key=True, default=uuid.uuid4, editable=False)
    pengguna = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="pengguna",
        on_delete=models.CASCADE,
        related_name="dokumen_ruang_kerja",
    )
    berkas = models.OneToOneField(
        "pemrosesan.BerkasDokumen",
        verbose_name="berkas",
        on_delete=models.CASCADE,
        related_name="ruang_kerja",
    )
    nama_tampilan = models.CharField("nama tampilan", max_length=200)
    catatan = models.TextField("catatan", blank=True)
    favorit = models.BooleanField("favorit", default=False)
    label = models.CharField("label", max_length=80, blank=True)
    terakhir_dibuka = models.DateTimeField("terakhir dibuka", null=True, blank=True)

    class Meta:
        verbose_name = "dokumen ruang kerja"
        verbose_name_plural = "dokumen ruang kerja"
        db_table = "dokumen_ruang_kerja"
        ordering = ["-diperbarui_pada"]
        indexes = [
            models.Index(fields=["pengguna", "-diperbarui_pada"], name="idx_ruang_pengguna"),
        ]

    def __str__(self) -> str:
        return self.nama_tampilan

    @property
    def ukuran_byte(self) -> int:
        """Ukuran berkas dokumen dalam byte."""
        return self.berkas.ukuran_byte if self.berkas else 0
