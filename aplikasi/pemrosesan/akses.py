"""
Pemeriksaan hak akses berkas dokumen.

Modul ini dipakai bersama oleh pembaca, penyunting, dan unduhan agar
aturan kepemilikan berkas hanya didefinisikan satu kali.
"""

from __future__ import annotations

from django.http import Http404

from aplikasi.pemrosesan.models import BerkasDokumen


def kunci_tamu(request) -> str:
    """Mengambil kunci tamu dari sesi permintaan."""
    return getattr(request, "kunci_tamu", "") or request.session.get("kunci_tamu", "")


def ambil_berkas_berhak(request, berkas_id) -> BerkasDokumen:
    """
    Mengambil berkas dokumen setelah memverifikasi hak akses pemohon.

    Parameter:
        request: Permintaan HTTP.
        berkas_id: ID berkas dokumen.

    Hasil:
        Rekaman berkas yang boleh diakses.

    Galat:
        Http404 bila berkas tidak ada atau bukan milik pemohon.
    """
    berkas = (
        BerkasDokumen.objects.select_related("pekerjaan")
        .filter(pk=berkas_id)
        .first()
    )

    if berkas is None:
        raise Http404("Berkas tidak ditemukan.")

    if not berkas.pekerjaan.boleh_diakses_oleh(request.user, kunci_tamu(request)):
        raise Http404("Berkas tidak ditemukan.")

    return berkas
