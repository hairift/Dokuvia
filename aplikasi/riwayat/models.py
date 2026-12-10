"""
Model riwayat aktivitas pengguna.

Riwayat mencatat tindakan penting yang berkaitan dengan dokumen tanpa
menyimpan isi dokumen itu sendiri.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models


class JenisAktivitas(models.TextChoices):
    """Jenis aktivitas yang dicatat pada riwayat."""

    UNGGAH = "unggah", "Unggah berkas"
    PEMROSESAN = "pemrosesan", "Pemrosesan"
    UNDUH = "unduh", "Unduh hasil"
    HAPUS = "hapus", "Hapus berkas"
    MASUK = "masuk", "Masuk"
    KELUAR = "keluar", "Keluar"
    PENGATURAN = "pengaturan", "Ubah pengaturan"
    KEAMANAN = "keamanan", "Peristiwa keamanan"


class RiwayatAktivitas(models.Model):
    """
    Satu baris riwayat aktivitas.

    Pengguna tamu tetap memperoleh riwayat selama sesinya aktif melalui
    kunci_tamu, namun riwayat tersebut tidak bertahan setelah sesi berakhir.
    """

    pengguna = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="pengguna",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="riwayat",
    )
    kunci_tamu = models.CharField("kunci tamu", max_length=64, blank=True, db_index=True)
    jenis = models.CharField(
        "jenis aktivitas", max_length=20, choices=JenisAktivitas.choices, db_index=True
    )
    kode_alat = models.CharField("kode alat", max_length=60, blank=True)
    nama_alat = models.CharField("nama alat", max_length=120, blank=True)
    keterangan = models.CharField("keterangan", max_length=255, blank=True)
    pekerjaan = models.ForeignKey(
        "pemrosesan.PekerjaanPemrosesan",
        verbose_name="pekerjaan",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="riwayat",
    )
    alamat_ip = models.GenericIPAddressField("alamat IP", null=True, blank=True)
    dibuat_pada = models.DateTimeField("dibuat pada", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "riwayat aktivitas"
        verbose_name_plural = "riwayat aktivitas"
        db_table = "riwayat_aktivitas"
        ordering = ["-dibuat_pada"]
        indexes = [
            models.Index(fields=["pengguna", "-dibuat_pada"], name="idx_riwayat_pengguna"),
            models.Index(fields=["kunci_tamu", "-dibuat_pada"], name="idx_riwayat_tamu"),
        ]

    def __str__(self) -> str:
        return f"{self.get_jenis_display()} - {self.nama_alat or self.keterangan}"

    @classmethod
    def catat(
        cls,
        pengguna=None,
        kunci_tamu: str = "",
        jenis: str = JenisAktivitas.PEMROSESAN,
        kode_alat: str = "",
        nama_alat: str = "",
        keterangan: str = "",
        pekerjaan=None,
        alamat_ip: str | None = None,
    ) -> "RiwayatAktivitas":
        """
        Mencatat satu aktivitas.

        Parameter disesuaikan dengan kebutuhan pemanggil. Bila pengguna
        tidak menyimpan riwayat pada preferensinya, pencatatan dilewati.
        """
        if pengguna is not None and pengguna.is_authenticated:
            try:
                profil = pengguna.profil
                if not profil.simpan_riwayat:
                    return cls()
            except Exception:  # noqa: BLE001 - profil mungkin belum dibuat
                pass

        return cls.objects.create(
            pengguna=pengguna if pengguna is not None and pengguna.is_authenticated else None,
            kunci_tamu=kunci_tamu or "",
            jenis=jenis,
            kode_alat=kode_alat,
            nama_alat=nama_alat,
            keterangan=keterangan[:255],
            pekerjaan=pekerjaan,
            alamat_ip=alamat_ip,
        )
