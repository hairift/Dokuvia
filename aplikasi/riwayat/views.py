"""
Tampilan riwayat aktivitas dan riwayat pemrosesan.
"""

from __future__ import annotations

from datetime import datetime

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render
from django.utils import timezone

from aplikasi.pemrosesan.models import PekerjaanPemrosesan, StatusPekerjaan
from aplikasi.pemrosesan.registri import semua_alat
from aplikasi.riwayat.models import JenisAktivitas, RiwayatAktivitas


@login_required
def daftar(request):
    """
    Menampilkan riwayat pemrosesan dengan pencarian dan penyaringan.

    Parameter kueri:
        cari: Kata kunci nama alat atau nama berkas.
        status: Status pekerjaan.
        alat: Kode alat.
        dari, sampai: Rentang tanggal dalam format YYYY-MM-DD.
        halaman: Nomor halaman paginasi.
    """
    kueri = PekerjaanPemrosesan.objects.filter(pengguna=request.user).prefetch_related("berkas")

    kata_kunci = (request.GET.get("cari") or "").strip()
    status = (request.GET.get("status") or "").strip()
    kode_alat = (request.GET.get("alat") or "").strip()
    dari = (request.GET.get("dari") or "").strip()
    sampai = (request.GET.get("sampai") or "").strip()

    if kata_kunci:
        kueri = kueri.filter(Q(nama_alat__icontains=kata_kunci) | Q(kode_alat__icontains=kata_kunci))

    if status in dict(StatusPekerjaan.choices):
        kueri = kueri.filter(status=status)

    if kode_alat:
        kueri = kueri.filter(kode_alat=kode_alat)

    if dari:
        try:
            tanggal = datetime.strptime(dari, "%Y-%m-%d")
            kueri = kueri.filter(dibuat_pada__gte=timezone.make_aware(tanggal))
        except ValueError:
            pass

    if sampai:
        try:
            tanggal = datetime.strptime(sampai, "%Y-%m-%d")
            kueri = kueri.filter(
                dibuat_pada__lt=timezone.make_aware(tanggal) + timezone.timedelta(days=1)
            )
        except ValueError:
            pass

    paginator = Paginator(kueri, 20)
    halaman = paginator.get_page(request.GET.get("halaman"))

    konteks = {
        "halaman_obj": halaman,
        "pekerjaan": halaman.object_list,
        "status_pilihan": StatusPekerjaan.choices,
        "alat_pilihan": semua_alat(),
        "filter": {
            "cari": kata_kunci,
            "status": status,
            "alat": kode_alat,
            "dari": dari,
            "sampai": sampai,
        },
        "jumlah_hasil": paginator.count,
        "ada_filter": any([kata_kunci, status, kode_alat, dari, sampai]),
        "judul_halaman": "Riwayat pemrosesan",
        "deskripsi_meta": "Riwayat lengkap pemrosesan dokumen Anda pada Dokuvia.",
    }
    return render(request, "riwayat/daftar.html", konteks)


@login_required
def aktivitas(request):
    """Menampilkan jejak aktivitas akun."""
    kueri = RiwayatAktivitas.objects.filter(pengguna=request.user).select_related("pekerjaan")

    jenis = (request.GET.get("jenis") or "").strip()
    if jenis in dict(JenisAktivitas.choices):
        kueri = kueri.filter(jenis=jenis)

    paginator = Paginator(kueri, 30)
    halaman = paginator.get_page(request.GET.get("halaman"))

    konteks = {
        "halaman_obj": halaman,
        "aktivitas": halaman.object_list,
        "jenis_pilihan": JenisAktivitas.choices,
        "jenis_aktif": jenis,
        "judul_halaman": "Jejak aktivitas",
        "deskripsi_meta": "Jejak aktivitas akun Dokuvia Anda.",
    }
    return render(request, "riwayat/aktivitas.html", konteks)
