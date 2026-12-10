"""
Backend autentikasi Dokuvia.

Mendukung masuk memakai alamat surel atau nama pengguna dalam satu
kolom yang sama.
"""

from __future__ import annotations

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q

Pengguna = get_user_model()


class BackendSurelAtauNamaPengguna(ModelBackend):
    """
    Backend yang mencocokkan identitas masuk dengan surel atau nama pengguna.

    Perbandingan surel tidak membedakan huruf besar dan kecil, sedangkan
    nama pengguna dicocokkan apa adanya.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        """
        Memverifikasi identitas dan sandi pengguna.

        Parameter:
            request: Permintaan HTTP saat ini.
            username: Surel atau nama pengguna.
            password: Sandi yang dimasukkan.

        Hasil:
            Objek pengguna bila kredensial valid, atau None.
        """
        identitas = username or kwargs.get("surel") or kwargs.get("email")
        if not identitas or password is None:
            return None

        identitas = str(identitas).strip()

        try:
            pengguna = Pengguna.objects.get(
                Q(surel__iexact=identitas) | Q(nama_pengguna__iexact=identitas)
            )
        except Pengguna.DoesNotExist:
            # Jalankan hashing tiruan agar waktu respons seragam dan
            # tidak membocorkan keberadaan akun.
            Pengguna().set_password(password)
            return None
        except Pengguna.MultipleObjectsReturned:
            pengguna = (
                Pengguna.objects.filter(surel__iexact=identitas).first()
                or Pengguna.objects.filter(nama_pengguna__iexact=identitas).first()
            )
            if pengguna is None:
                return None

        if pengguna.check_password(password) and self.user_can_authenticate(pengguna):
            return pengguna

        return None

    def user_can_authenticate(self, user) -> bool:
        """Menolak pengguna yang dinonaktifkan."""
        return bool(user is not None and user.is_active)
