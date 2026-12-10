"""
Pembaca variabel lingkungan untuk proyek Dokuvia.

Modul ini sengaja tidak bergantung pada Django agar dapat dipakai
sebelum kerangka kerja dimuat, termasuk saat berkas pengaturan dibaca.
"""

from __future__ import annotations

import os
from pathlib import Path


def muat_berkas_env(jalur: Path) -> None:
    """
    Memuat pasangan kunci dan nilai dari berkas .env ke variabel lingkungan.

    Nilai yang sudah ada di lingkungan sistem tidak akan ditimpa, sehingga
    konfigurasi produksi tetap diutamakan.

    Parameter:
        jalur: Lokasi berkas .env yang akan dibaca.
    """
    if not jalur.is_file():
        return

    for baris in jalur.read_text(encoding="utf-8").splitlines():
        baris = baris.strip()

        # Lewati baris kosong dan komentar.
        if not baris or baris.startswith("#"):
            continue

        if "=" not in baris:
            continue

        kunci, nilai = baris.split("=", 1)
        kunci = kunci.strip()
        nilai = nilai.strip().strip('"').strip("'")

        # Dukungan komentar di akhir baris untuk nilai tanpa tanda kutip.
        if " #" in nilai and not nilai.startswith(("'", '"')):
            nilai = nilai.split(" #", 1)[0].strip()

        os.environ.setdefault(kunci, nilai)


def teks(nama: str, bawaan: str | None = None, wajib: bool = False) -> str:
    """
    Membaca variabel lingkungan bertipe teks.

    Parameter:
        nama: Nama variabel lingkungan.
        bawaan: Nilai cadangan bila variabel tidak tersedia.
        wajib: Bila benar, variabel harus tersedia dan tidak boleh kosong.

    Hasil:
        Nilai variabel lingkungan sebagai teks.
    """
    nilai = os.environ.get(nama)

    if nilai is None or nilai == "":
        if wajib:
            raise RuntimeError(
                f"Variabel lingkungan {nama} wajib diisi. "
                f"Salin berkas .env.example menjadi .env lalu lengkapi nilainya."
            )
        return bawaan if bawaan is not None else ""

    return nilai


def angka(nama: str, bawaan: int) -> int:
    """Membaca variabel lingkungan bertipe bilangan bulat."""
    nilai = os.environ.get(nama)

    if nilai is None or nilai.strip() == "":
        return bawaan

    try:
        return int(nilai)
    except ValueError as galat:
        raise RuntimeError(f"Variabel lingkungan {nama} harus berupa bilangan bulat.") from galat


def pecahan(nama: str, bawaan: float) -> float:
    """Membaca variabel lingkungan bertipe bilangan pecahan."""
    nilai = os.environ.get(nama)

    if nilai is None or nilai.strip() == "":
        return bawaan

    try:
        return float(nilai)
    except ValueError as galat:
        raise RuntimeError(f"Variabel lingkungan {nama} harus berupa bilangan.") from galat


def boolean(nama: str, bawaan: bool = False) -> bool:
    """Membaca variabel lingkungan bertipe boolean."""
    nilai = os.environ.get(nama)

    if nilai is None or nilai.strip() == "":
        return bawaan

    return nilai.strip().lower() in {"1", "true", "ya", "yes", "on", "aktif"}


def daftar(nama: str, bawaan: tuple[str, ...] = ()) -> list[str]:
    """Membaca variabel lingkungan berisi daftar yang dipisahkan tanda koma."""
    nilai = os.environ.get(nama)

    if nilai is None or nilai.strip() == "":
        return list(bawaan)

    return [butir.strip() for butir in nilai.split(",") if butir.strip()]
