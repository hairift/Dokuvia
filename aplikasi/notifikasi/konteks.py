"""Pemroses konteks untuk notifikasi."""

from __future__ import annotations


def notifikasi_belum_dibaca(request) -> dict:
    """
    Menyediakan jumlah notifikasi yang belum dibaca.

    Hasil:
        Kamus berisi jumlah notifikasi dan daftar terbaru.
    """
    pengguna = getattr(request, "user", None)

    if pengguna is None or not pengguna.is_authenticated:
        return {"jumlah_notifikasi": 0, "notifikasi_terbaru": []}

    try:
        belum_dibaca = pengguna.notifikasi.filter(dibaca_pada__isnull=True)
        return {
            "jumlah_notifikasi": belum_dibaca.count(),
            "notifikasi_terbaru": list(belum_dibaca.order_by("-dibuat_pada")[:5]),
        }
    except Exception:  # noqa: BLE001 - migrasi mungkin belum dijalankan
        return {"jumlah_notifikasi": 0, "notifikasi_terbaru": []}
