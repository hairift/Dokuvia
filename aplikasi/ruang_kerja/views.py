"""
Tampilan ruang kerja dokumen.

Ruang kerja menyimpan dokumen yang sengaja disimpan pengguna agar dapat
dipakai kembali sebagai masukan alat lain.
"""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from aplikasi.pemrosesan.akses import ambil_berkas_berhak
from aplikasi.pemrosesan.models import BerkasDokumen, PeranBerkas
from aplikasi.riwayat.models import JenisAktivitas, RiwayatAktivitas
from aplikasi.ruang_kerja.models import DokumenRuangKerja


@login_required
def daftar(request):
    """Menampilkan dokumen yang tersimpan di ruang kerja."""
    kueri = DokumenRuangKerja.objects.filter(pengguna=request.user).select_related("berkas")

    kata_kunci = (request.GET.get("cari") or "").strip()
    label = (request.GET.get("label") or "").strip()

    if kata_kunci:
        kueri = kueri.filter(
            Q(nama_tampilan__icontains=kata_kunci) | Q(catatan__icontains=kata_kunci)
        )

    if label:
        kueri = kueri.filter(label=label)

    if request.GET.get("favorit") == "1":
        kueri = kueri.filter(favorit=True)

    daftar_label = (
        DokumenRuangKerja.objects.filter(pengguna=request.user)
        .exclude(label="")
        .values_list("label", flat=True)
        .distinct()
    )

    paginator = Paginator(kueri, 24)
    halaman = paginator.get_page(request.GET.get("halaman"))

    konteks = {
        "halaman_obj": halaman,
        "dokumen": halaman.object_list,
        "daftar_label": list(daftar_label),
        "filter": {"cari": kata_kunci, "label": label, "favorit": request.GET.get("favorit", "")},
        "jumlah": paginator.count,
        "judul_halaman": "Ruang kerja",
        "deskripsi_meta": "Kumpulan dokumen yang Anda simpan pada Dokuvia.",
    }
    return render(request, "ruang_kerja/daftar.html", konteks)


@login_required
@require_POST
def simpan(request, berkas_id):
    """
    Menyimpan berkas hasil ke ruang kerja pengguna.

    Parameter:
        berkas_id: ID berkas keluaran yang akan disimpan.
    """
    berkas = ambil_berkas_berhak(request, berkas_id)

    if berkas.peran != PeranBerkas.KELUARAN:
        messages.error(request, "Hanya berkas hasil pemrosesan yang dapat disimpan.")
        return redirect("pemrosesan:status", pekerjaan_id=berkas.pekerjaan_id)

    if not berkas.jalur_lengkap.is_file():
        messages.error(request, "Berkas fisik sudah tidak tersedia.")
        return redirect("pemrosesan:status", pekerjaan_id=berkas.pekerjaan_id)

    dokumen, dibuat = DokumenRuangKerja.objects.get_or_create(
        pengguna=request.user,
        berkas=berkas,
        defaults={
            "nama_tampilan": berkas.nama_asli,
            "label": berkas.pekerjaan.nama_alat,
        },
    )

    if dibuat:
        RiwayatAktivitas.catat(
            pengguna=request.user,
            jenis=JenisAktivitas.PENGATURAN,
            keterangan=f"Menyimpan {berkas.nama_asli} ke ruang kerja",
            pekerjaan=berkas.pekerjaan,
            alamat_ip=request.META.get("REMOTE_ADDR"),
        )
        messages.success(request, "Dokumen disimpan ke ruang kerja.")
    else:
        messages.info(request, "Dokumen ini sudah ada di ruang kerja Anda.")

    tujuan = request.POST.get("berikutnya") or "ruang_kerja:daftar"
    return redirect(tujuan)


@login_required
@require_POST
def hapus(request, dokumen_id):
    """Menghapus dokumen dari ruang kerja tanpa menghapus berkas aslinya."""
    dokumen = get_object_or_404(DokumenRuangKerja, pk=dokumen_id, pengguna=request.user)
    dokumen.delete()

    messages.success(request, "Dokumen dikeluarkan dari ruang kerja.")
    return redirect("ruang_kerja:daftar")


@login_required
@require_POST
def ubah_favorit(request, dokumen_id):
    """Mengubah status favorit sebuah dokumen."""
    dokumen = get_object_or_404(DokumenRuangKerja, pk=dokumen_id, pengguna=request.user)
    dokumen.favorit = not dokumen.favorit
    dokumen.save(update_fields=["favorit"])

    return redirect("ruang_kerja:daftar")


@login_required
def buka(request, dokumen_id):
    """Membuka dokumen ruang kerja pada pembaca PDF."""
    dokumen = get_object_or_404(DokumenRuangKerja, pk=dokumen_id, pengguna=request.user)

    if not dokumen.berkas.jalur_lengkap.is_file():
        messages.error(request, "Berkas dokumen sudah tidak tersedia di penyimpanan.")
        return redirect("ruang_kerja:daftar")

    dokumen.terakhir_dibuka = timezone.now()
    dokumen.save(update_fields=["terakhir_dibuka"])

    return redirect("pembaca:baca", berkas_id=dokumen.berkas_id)
