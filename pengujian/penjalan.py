"""
Penjalan pengujian Dokuvia.

Django secara bawaan hanya menemukan berkas yang diawali kata ``test``.
Proyek ini memakai nama berkas berbahasa Indonesia dengan awalan ``uji_``,
sehingga pola penemuan berkas perlu disesuaikan. Perintah ``manage.py test``
selalu mengirim pola bawaan ``test*.py`` secara eksplisit, sehingga pola
tersebut diganti bila pemanggil tidak meminta pola lain.
"""

from __future__ import annotations

from django.test.runner import DiscoverRunner

POLA_BERKAS = "uji_*.py"
POLA_BAWAAN_DJANGO = "test*.py"


class PenjalanUji(DiscoverRunner):
    """Penjalan pengujian yang mengenali berkas ``uji_*.py``."""

    def __init__(self, *args, **kwargs):
        pola = kwargs.get("pattern")
        if not pola or pola == POLA_BAWAAN_DJANGO:
            kwargs["pattern"] = POLA_BERKAS
        super().__init__(*args, **kwargs)
