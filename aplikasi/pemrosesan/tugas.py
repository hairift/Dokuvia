"""
Tugas Celery untuk Dokuvia.

Berkas ini juga menyediakan fungsi pembersihan yang dapat dijalankan
tanpa Celery melalui perintah manajemen.
"""

from __future__ import annotations

import logging

from celery import shared_task
from django.utils import timezone

pencatat = logging.getLogger("dokuvia.tugas")


@shared_task(name="aplikasi.pemrosesan.tugas.jalankan_pekerjaan")
def jalankan_pekerjaan_tugas(pekerjaan_id: str) -> str:
    """
    Menjalankan satu pekerjaan pemrosesan melalui Celery.

    Parameter:
        pekerjaan_id: ID pekerjaan dalam bentuk teks.

    Hasil:
        Status akhir pekerjaan.
    """
    from aplikasi.pemrosesan.mesin import jalankan_pekerjaan
    from aplikasi.pemrosesan.models import PekerjaanPemrosesan

    jalankan_pekerjaan(pekerjaan_id)

    try:
        pekerjaan = PekerjaanPemrosesan.objects.get(pk=pekerjaan_id)
        return pekerjaan.status
    except PekerjaanPemrosesan.DoesNotExist:
        return "tidak_ditemukan"


@shared_task(name="aplikasi.pemrosesan.tugas.bersihkan_dokumen_kedaluwarsa")
def bersihkan_dokumen_kedaluwarsa() -> int:
    """
    Menghapus berkas fisik dan rekaman pekerjaan yang sudah kedaluwarsa.

    Hasil:
        Jumlah pekerjaan yang dibersihkan.
    """
    from aplikasi.pemrosesan.models import PekerjaanPemrosesan, StatusPekerjaan
    from aplikasi.pemrosesan.penyimpanan import hapus_berkas_pekerjaan

    sekarang = timezone.now()

    # Bersihkan pekerjaan yang sudah melewati masa simpan.
    kedaluwarsa = PekerjaanPemrosesan.objects.filter(
        kedaluwarsa_pada__lte=sekarang
    ).exclude(status=StatusPekerjaan.KEDALUWARSA)

    jumlah = 0
    for pekerjaan in kedaluwarsa.iterator(chunk_size=100):
        hapus_berkas_pekerjaan(pekerjaan)
        pekerjaan.tandai_kedaluwarsa()
        jumlah += 1

    # Hapus rekaman pekerjaan lama agar basis data tidak membengkak.
    batas_simpan = sekarang - timezone.timedelta(days=30)
    PekerjaanPemrosesan.objects.filter(
        status=StatusPekerjaan.KEDALUWARSA, kedaluwarsa_pada__lt=batas_simpan
    ).delete()

    if jumlah:
        pencatat.info("Membersihkan %s pekerjaan kedaluwarsa.", jumlah)

    return jumlah


@shared_task(name="aplikasi.pemrosesan.tugas.tandai_pekerjaan_macet")
def tandai_pekerjaan_macet() -> int:
    """
    Menandai pekerjaan yang berjalan melewati batas waktu sebagai gagal.

    Hasil:
        Jumlah pekerjaan yang ditandai.
    """
    from aplikasi.pemrosesan.mesin import tandai_pekerjaan_macet as tandai

    jumlah = tandai()
    if jumlah:
        pencatat.warning("%s pekerjaan macet ditandai gagal.", jumlah)
    return jumlah
