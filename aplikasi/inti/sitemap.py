"""
Peta situs untuk mesin pencari.
"""

from __future__ import annotations

from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from django.utils import timezone


class SitemapStatis(Sitemap):
    """
    Peta situs berisi halaman publik utama Dokuvia.

    Halaman alat dimasukkan satu per satu agar setiap alat memiliki
    entri tersendiri pada mesin pencari.
    """

    changefreq = "weekly"
    priority = 0.7

    def items(self) -> list[dict]:
        """Mengembalikan daftar halaman publik."""
        from aplikasi.pemrosesan.registri import semua_alat

        halaman = [
            {"nama": "inti:beranda", "prioritas": 1.0, "frekuensi": "daily"},
            {"nama": "alat_pdf:katalog", "prioritas": 0.9, "frekuensi": "weekly"},
            {"nama": "tentang", "prioritas": 0.5, "frekuensi": "monthly"},
            {"nama": "privasi", "prioritas": 0.4, "frekuensi": "monthly"},
            {"nama": "lisensi", "prioritas": 0.4, "frekuensi": "yearly"},
            {"nama": "dokumentasi", "prioritas": 0.5, "frekuensi": "monthly"},
        ]

        for alat in semua_alat():
            halaman.append(
                {
                    "nama": "alat_pdf:detail",
                    "argumen": (alat.kode,),
                    "prioritas": 0.8 if alat.unggulan else 0.6,
                    "frekuensi": "weekly",
                }
            )

        return halaman

    def location(self, butir: dict) -> str:
        """Mengembalikan alamat relatif sebuah halaman."""
        return reverse(butir["nama"], args=butir.get("argumen", ()))

    def lastmod(self, butir: dict):
        """Waktu perubahan terakhir halaman."""
        return timezone.now()

    def priority(self, butir: dict) -> float:
        """Prioritas halaman pada peta situs."""
        return butir.get("prioritas", 0.5)

    def changefreq(self, butir: dict) -> str:
        """Frekuensi perubahan halaman."""
        return butir.get("frekuensi", "monthly")
