"""
Perintah manajemen untuk memeriksa kesiapan mesin pemrosesan.

Perintah ini melaporkan ketersediaan setiap mesin eksternal yang dibutuhkan
oleh alat Dokuvia, sehingga administrator dapat mengetahui alat mana yang
belum dapat dipakai sebelum pengguna menemukannya sendiri.

Contoh pemakaian:
    python manage.py periksa_mesin
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand


def _jalankan(biner: str, argumen: list[str], batas: int = 20) -> tuple[bool, str]:
    """
    Menjalankan perintah pemeriksaan versi.

    Parameter:
        biner: Nama atau jalur biner.
        argumen: Argumen untuk menampilkan versi.
        batas: Batas waktu dalam detik.

    Hasil:
        Pasangan status keberhasilan dan teks keluaran ringkas.
    """
    try:
        hasil = subprocess.run(
            [biner, *argumen],
            capture_output=True,
            text=True,
            timeout=batas,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as galat:
        return False, type(galat).__name__

    keluaran = (hasil.stdout or hasil.stderr or "").strip().splitlines()
    return hasil.returncode == 0, keluaran[0] if keluaran else ""


class Command(BaseCommand):
    """Melaporkan kesiapan mesin eksternal yang dipakai Dokuvia."""

    help = "Memeriksa ketersediaan LibreOffice, Tesseract, dan pustaka Python."

    def handle(self, *args, **opsi):
        from aplikasi.pemrosesan.layanan.konversi_masuk import cari_libreoffice
        from aplikasi.pemrosesan.layanan.ocr import cari_tesseract

        baris: list[tuple[str, bool, str]] = []

        # -------------------------------------------------------------------
        # LibreOffice
        # -------------------------------------------------------------------
        soffice = cari_libreoffice()
        if soffice:
            berhasil, versi = _jalankan(soffice, ["--version"])
            baris.append(("LibreOffice", berhasil, versi or soffice))
        else:
            baris.append(
                (
                    "LibreOffice",
                    False,
                    "tidak ditemukan, atur DOKUVIA_LOKASI_LIBREOFFICE",
                )
            )

        # -------------------------------------------------------------------
        # Tesseract
        # -------------------------------------------------------------------
        tesseract = cari_tesseract()
        if tesseract:
            berhasil, versi = _jalankan(tesseract, ["--version"])
            bahasa = ""
            try:
                keluaran = subprocess.run(
                    [tesseract, "--list-langs"],
                    capture_output=True,
                    text=True,
                    timeout=20,
                    check=False,
                )
                daftar = [
                    larik.strip()
                    for larik in (keluaran.stdout or "").splitlines()[1:]
                    if larik.strip()
                ]
                bahasa = f"bahasa: {', '.join(daftar)}" if daftar else "bahasa: tidak ada"
            except (OSError, subprocess.SubprocessError):
                bahasa = "bahasa: tidak dapat diperiksa"

            baris.append(("Tesseract", berhasil, f"{versi or tesseract} ({bahasa})"))
        else:
            baris.append(
                ("Tesseract", False, "tidak ditemukan, atur DOKUVIA_LOKASI_TESSERACT")
            )

        # -------------------------------------------------------------------
        # Pustaka Python
        # -------------------------------------------------------------------
        for nama_modul, label in (
            ("pypdf", "pypdf"),
            ("pypdfium2", "pypdfium2"),
            ("reportlab", "reportlab"),
            ("PIL", "Pillow"),
            ("docx", "python-docx"),
            ("openpyxl", "openpyxl"),
            ("pptx", "python-pptx"),
            ("pyhanko", "pyHanko"),
        ):
            try:
                modul = __import__(nama_modul)
                versi = getattr(modul, "__version__", "") or getattr(
                    modul, "Version", ""
                )
                baris.append((label, True, str(versi) or "terpasang"))
            except ImportError:
                baris.append((label, False, "belum terpasang"))

        # -------------------------------------------------------------------
        # Basis data dan antrean
        # -------------------------------------------------------------------
        from django.db import connection

        try:
            with connection.cursor() as kursor:
                kursor.execute("SELECT version()")
                versi_basis = kursor.fetchone()[0]
            baris.append(("PostgreSQL", True, versi_basis.split(",")[0]))
        except Exception as galat:  # noqa: BLE001
            baris.append(("PostgreSQL", False, f"tidak dapat dihubungi: {type(galat).__name__}"))

        mode = getattr(settings, "MODE_ANTREAN", "sebaris")
        if mode == "seleri":
            from django.core.cache import cache

            try:
                cache.set("dokuvia-periksa-mesin", "ok", timeout=10)
                siap = cache.get("dokuvia-periksa-mesin") == "ok"
                baris.append(("Redis", siap, "terhubung" if siap else "tidak menjawab"))
            except Exception as galat:  # noqa: BLE001
                baris.append(("Redis", False, f"galat: {type(galat).__name__}"))
        else:
            baris.append(("Redis", True, f"tidak diperlukan pada mode {mode}"))

        # -------------------------------------------------------------------
        # Cetak laporan
        # -------------------------------------------------------------------
        self.stdout.write("")
        self.stdout.write(self.style.MIGRATE_HEADING("Kesiapan mesin Dokuvia"))
        self.stdout.write("")

        lebar = max(len(nama) for nama, _, _ in baris) + 2
        gagal = 0

        for nama, siap, keterangan in baris:
            tanda = self.style.SUCCESS("SIAP") if siap else self.style.ERROR("BELUM")
            self.stdout.write(f"  {nama.ljust(lebar)} {tanda}  {keterangan}")
            if not siap:
                gagal += 1

        self.stdout.write("")

        if gagal:
            self.stdout.write(
                self.style.WARNING(
                    f"{gagal} komponen belum siap. Alat yang bergantung padanya akan "
                    "menampilkan pesan galat sampai komponen tersebut tersedia."
                )
            )
        else:
            self.stdout.write(self.style.SUCCESS("Seluruh komponen siap dipakai."))
