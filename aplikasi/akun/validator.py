"""
Validator kekuatan sandi.

Melengkapi validator bawaan Django dengan aturan tambahan yang
mendorong penggunaan sandi yang benar-benar kuat.
"""

from __future__ import annotations

import re

from django.core.exceptions import ValidationError

# Daftar potongan sandi yang sering dipakai dan mudah ditebak.
POLA_LEMAH = [
    "password",
    "sandi",
    "123456",
    "qwerty",
    "admin",
    "dokuvia",
    "iloveyou",
    "welcome",
    "rahasia",
]


class ValidatorKekuatanSandi:
    """
    Memeriksa variasi karakter dan pola sandi yang lemah.

    Aturan:
        Minimal delapan karakter.
        Mengandung huruf dan angka.
        Tidak memakai kata sandi umum.
        Tidak mengandung pengulangan karakter yang berlebihan.
    """

    def validate(self, password: str, user=None) -> None:
        """
        Memvalidasi sandi.

        Parameter:
            password: Sandi yang diperiksa.
            user: Pengguna terkait, bila ada.

        Galat:
            ValidationError bila sandi tidak memenuhi aturan.
        """
        kesalahan: list[str] = []

        if len(password) < 8:
            kesalahan.append("Sandi minimal 8 karakter.")

        if not re.search(r"[A-Za-z]", password):
            kesalahan.append("Sandi harus mengandung huruf.")

        if not re.search(r"\d", password):
            kesalahan.append("Sandi harus mengandung angka.")

        huruf_kecil = password.lower()
        for pola in POLA_LEMAH:
            if pola in huruf_kecil:
                kesalahan.append("Sandi tidak boleh memuat kata yang mudah ditebak.")
                break

        if re.search(r"(.)\1{3,}", password):
            kesalahan.append("Sandi tidak boleh berisi karakter yang sama berulang.")

        if user is not None:
            identitas = {
                getattr(user, "surel", "") or "",
                getattr(user, "nama_pengguna", "") or "",
            }
            for nilai in identitas:
                if nilai and len(nilai) >= 4 and nilai.lower() in huruf_kecil:
                    kesalahan.append("Sandi tidak boleh memuat surel atau nama pengguna.")
                    break

        if kesalahan:
            raise ValidationError(kesalahan, code="sandi_lemah")

    def get_help_text(self) -> str:
        """Mengembalikan teks bantuan aturan sandi."""
        return (
            "Sandi minimal 10 karakter, mengandung huruf dan angka, serta tidak memuat "
            "kata yang mudah ditebak."
        )
