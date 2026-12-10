"""
Pengirim pekerjaan ke antrean pemrosesan.

Mendukung tiga mode:
    langsung  Menjalankan pekerjaan pada proses yang sama (dipakai pengujian).
    sebaris   Menjalankan pekerjaan pada kumpulan thread di dalam proses web.
    seleri    Mengirim pekerjaan ke pekerja Celery melalui Redis.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor

from django.conf import settings
from django.db import connections

pencatat = logging.getLogger("dokuvia.antrean")

# Kumpulan thread dibuat sekali agar tidak membebani setiap permintaan.
_kumpulan_pekerja: ThreadPoolExecutor | None = None


def _ambil_kumpulan() -> ThreadPoolExecutor:
    """Mengembalikan kumpulan thread bersama, membuatnya bila belum ada."""
    global _kumpulan_pekerja
    if _kumpulan_pekerja is None:
        _kumpulan_pekerja = ThreadPoolExecutor(
            max_workers=max(1, settings.JUMLAH_PEKERJA_SEBARIS),
            thread_name_prefix="dokuvia-pekerja",
        )
    return _kumpulan_pekerja


def _jalankan_di_thread(pekerjaan_id) -> None:
    """
    Menjalankan pekerjaan di dalam thread terpisah.

    Koneksi basis data ditutup setelah pekerjaan selesai agar tidak
    menggantung pada thread pekerja.
    """
    from aplikasi.pemrosesan.mesin import jalankan_pekerjaan

    try:
        jalankan_pekerjaan(pekerjaan_id)
    finally:
        connections.close_all()


def kirim_ke_antrean(pekerjaan) -> str:
    """
    Mengirim pekerjaan ke antrean sesuai mode yang dikonfigurasi.

    Parameter:
        pekerjaan: Rekaman PekerjaanPemrosesan yang akan dijalankan.

    Hasil:
        Nama mode antrean yang dipakai.
    """
    mode = (settings.MODE_ANTREAN or "sebaris").lower()

    if mode == "langsung":
        from aplikasi.pemrosesan.mesin import jalankan_pekerjaan

        jalankan_pekerjaan(pekerjaan.id)
        return "langsung"

    if mode == "seleri":
        try:
            from aplikasi.pemrosesan.tugas import jalankan_pekerjaan_tugas

            jalankan_pekerjaan_tugas.delay(str(pekerjaan.id))
            return "seleri"
        except Exception as galat:  # noqa: BLE001 - broker bisa tidak tersedia
            pencatat.warning(
                "Broker Celery tidak tersedia (%s). Pekerjaan dijalankan pada thread lokal.",
                galat,
            )
            _ambil_kumpulan().submit(_jalankan_di_thread, pekerjaan.id)
            return "sebaris"

    _ambil_kumpulan().submit(_jalankan_di_thread, pekerjaan.id)
    return "sebaris"
