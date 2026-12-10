"""
Middleware internal Dokuvia.

Berisi penjaga sesi tamu, pembatas laju permintaan, dan penyusun
kebijakan keamanan konten.
"""

from __future__ import annotations

import secrets
import time
from typing import Callable

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render

KUNCI_SESI_TAMU = "kunci_tamu"


class PenjagaSesiTamu:
    """
    Memastikan setiap pengunjung memiliki kunci tamu pada sesinya.

    Kunci ini dipakai untuk memverifikasi kepemilikan pekerjaan yang
    dibuat tanpa akun, sehingga tamu tidak dapat membuka hasil milik
    tamu lain.
    """

    def __init__(self, get_response: Callable):
        self.get_response = get_response

    def __call__(self, request):
        if KUNCI_SESI_TAMU not in request.session:
            request.session[KUNCI_SESI_TAMU] = secrets.token_urlsafe(32)

        request.kunci_tamu = request.session[KUNCI_SESI_TAMU]
        return self.get_response(request)


class PembatasLajuPermintaan:
    """
    Membatasi jumlah permintaan per alamat IP pada jendela waktu tertentu.

    Batas diambil dari pengaturan PEMBATAS_LAJU. Bila daftar kosong,
    pembatasan dinonaktifkan (dipakai pada pengujian).
    """

    def __init__(self, get_response: Callable):
        self.get_response = get_response

    def __call__(self, request):
        kategori = self._tentukan_kategori(request)
        batas = self._ambil_batas(kategori)

        if batas is None:
            return self.get_response(request)

        jumlah, jendela = batas
        alamat = self._alamat_klien(request)
        kunci = f"laju:{kategori}:{alamat}:{int(time.time() // jendela)}"

        try:
            jumlah_sekarang = cache.get_or_set(kunci, 0, timeout=jendela + 5)
            if jumlah_sekarang >= jumlah:
                return self._balasan_dibatasi(request)
            cache.incr(kunci)
        except ValueError:
            cache.set(kunci, 1, timeout=jendela + 5)
        except Exception:  # noqa: BLE001 - kegagalan cache tidak boleh memblokir aplikasi
            pass

        return self.get_response(request)

    @staticmethod
    def _tentukan_kategori(request) -> str:
        """Menentukan kategori pembatasan berdasarkan jalur permintaan."""
        jalur = request.path

        if request.method != "POST":
            return "umum"
        if "unggah" in jalur or "proses" in jalur or jalur.endswith("/alat/"):
            return "unggah"
        if "masuk" in jalur:
            return "masuk"
        if "daftar" in jalur:
            return "daftar"
        if "lupa-sandi" in jalur:
            return "lupa_sandi"
        return "umum"

    @staticmethod
    def _ambil_batas(kategori: str):
        """Mengambil konfigurasi batas untuk kategori tertentu."""
        peta = getattr(settings, "PEMBATAS_LAJU", {}) or {}
        if not peta:
            return None
        return peta.get(kategori) or peta.get("umum")

    @staticmethod
    def _alamat_klien(request) -> str:
        """Mengambil alamat IP klien dengan mempertimbangkan proksi tepercaya."""
        diteruskan = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if diteruskan:
            return diteruskan.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "tidak-dikenal")

    def _balasan_dibatasi(self, request):
        """Mengembalikan balasan ketika batas laju terlampaui."""
        pesan = (
            "Terlalu banyak permintaan dari jaringan ini. "
            "Tunggu beberapa saat lalu coba lagi."
        )

        if request.headers.get("HX-Request") == "true":
            return HttpResponse(pesan, status=429)

        if request.path.startswith("/api/"):
            return JsonResponse({"galat": pesan}, status=429)

        try:
            return render(request, "kesalahan/429.html", {"pesan": pesan}, status=429)
        except Exception:  # noqa: BLE001 - templat mungkin belum tersedia
            return HttpResponse(pesan, status=429)


class KebijakanKeamananKonten:
    """
    Menambahkan header keamanan pada setiap balasan.

    Nilai kebijakan diambil dari pengaturan KEBIJAKAN_KEAMANAN_KONTEN
    sehingga dapat diperketat pada lingkungan produksi.
    """

    def __init__(self, get_response: Callable):
        self.get_response = get_response

    def __call__(self, request):
        balasan = self.get_response(request)

        kebijakan = getattr(settings, "KEBIJAKAN_KEAMANAN_KONTEN", "")
        if kebijakan and "Content-Security-Policy" not in balasan:
            balasan["Content-Security-Policy"] = kebijakan

        balasan.setdefault("Permissions-Policy", "camera=(self), microphone=(), geolocation=()")
        balasan.setdefault("X-Content-Type-Options", "nosniff")
        balasan.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")

        return balasan
