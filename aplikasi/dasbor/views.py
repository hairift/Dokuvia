"""
Tampilan dasbor pengguna.

Seluruh angka pada dasbor berasal dari kueri basis data nyata, bukan
nilai contoh.
"""

from __future__ import annotations

from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone

from aplikasi.pemrosesan.models import PekerjaanPemrosesan, StatusPekerjaan
from aplikasi.pemrosesan.registri import KATEGORI_ALAT, ambil_alat
from aplikasi.riwayat.models import RiwayatAktivitas


def _kueri_pekerjaan(request):
    """Mengembalikan kueri pekerjaan milik pengguna saat ini."""
    if request.user.is_authenticated:
        return PekerjaanPemrosesan.objects.filter(pengguna=request.user)

    kunci = getattr(request, "kunci_tamu", "") or request.session.get("kunci_tamu", "")
    return PekerjaanPemrosesan.objects.filter(kunci_tamu=kunci, pengguna__isnull=True)


@login_required
def beranda(request):
    """Menampilkan ringkasan aktivitas pengguna."""
    kueri = _kueri_pekerjaan(request)

    agregat = kueri.aggregate(
        total=Count("id"),
        selesai=Count("id", filter=Q(status=StatusPekerjaan.SELESAI)),
        gagal=Count("id", filter=Q(status=StatusPekerjaan.GAGAL)),
        berjalan=Count(
            "id",
            filter=Q(status__in=[StatusPekerjaan.MENUNGGU, StatusPekerjaan.ANTREAN, StatusPekerjaan.DIPROSES]),
        ),
        halaman=Sum("jumlah_halaman_keluaran", filter=Q(status=StatusPekerjaan.SELESAI)),
        ukuran=Sum("ukuran_keluaran", filter=Q(status=StatusPekerjaan.SELESAI)),
    )

    pekerjaan_terakhir = list(kueri.select_related("pengguna")[:8])

    alat_populer = (
        kueri.values("kode_alat", "nama_alat", "kategori_alat")
        .annotate(jumlah=Count("id"))
        .order_by("-jumlah")[:5]
    )

    for butir in alat_populer:
        alat = ambil_alat(butir["kode_alat"])
        butir["ringkasan"] = alat.ringkasan if alat else ""
        butir["ikon"] = alat.ikon if alat else "file"
        butir["kategori_nama"] = KATEGORI_ALAT.get(butir["kategori_alat"], {}).get("nama", "")

    tujuh_hari = timezone.now() - timedelta(days=7)
    aktivitas_harian = (
        kueri.filter(dibuat_pada__gte=tujuh_hari)
        .extra(select={"tanggal": "date(dibuat_pada)"})
        .values("tanggal")
        .annotate(jumlah=Count("id"))
        .order_by("tanggal")
    )

    # Grafik batang membutuhkan tinggi relatif terhadap nilai tertinggi.
    deret_aktivitas = list(aktivitas_harian)
    puncak = max([butir["jumlah"] for butir in deret_aktivitas], default=0)
    for butir in deret_aktivitas:
        butir["tinggi"] = (
            round((butir["jumlah"] / puncak) * 100) if puncak else 0
        )

    konteks = {
        "statistik": {
            "total": agregat["total"] or 0,
            "selesai": agregat["selesai"] or 0,
            "gagal": agregat["gagal"] or 0,
            "berjalan": agregat["berjalan"] or 0,
            "halaman": agregat["halaman"] or 0,
            "ukuran": agregat["ukuran"] or 0,
        },
        "pekerjaan_terakhir": pekerjaan_terakhir,
        "alat_populer": alat_populer,
        "aktivitas_harian": deret_aktivitas,
        "riwayat_terakhir": RiwayatAktivitas.objects.filter(
            pengguna=request.user
        )[:6],
        "judul_halaman": "Dasbor",
        "deskripsi_meta": "Ringkasan aktivitas dan statistik pemrosesan dokumen Anda.",
    }
    return render(request, "dasbor/beranda.html", konteks)


@login_required
def statistik(request):
    """Menyediakan data statistik dalam bentuk JSON untuk grafik."""
    kueri = _kueri_pekerjaan(request)

    per_status = list(kueri.values("status").annotate(jumlah=Count("id")).order_by())
    per_alat = list(
        kueri.values("nama_alat").annotate(jumlah=Count("id")).order_by("-jumlah")[:10]
    )
    per_kategori = list(
        kueri.values("kategori_alat").annotate(jumlah=Count("id")).order_by("-jumlah")
    )

    empat_belas_hari = timezone.now() - timedelta(days=14)
    per_hari = list(
        kueri.filter(dibuat_pada__gte=empat_belas_hari)
        .extra(select={"tanggal": "date(dibuat_pada)"})
        .values("tanggal")
        .annotate(jumlah=Count("id"))
        .order_by("tanggal")
    )

    return JsonResponse(
        {
            "per_status": per_status,
            "per_alat": per_alat,
            "per_kategori": per_kategori,
            "per_hari": [
                {"tanggal": str(butir["tanggal"]), "jumlah": butir["jumlah"]} for butir in per_hari
            ],
        }
    )
