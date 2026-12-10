"""
Tampilan pemrosesan: status pekerjaan, unduhan, dan pengelolaan hasil.
"""

from __future__ import annotations

import logging
from pathlib import Path

from django.contrib import messages
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from aplikasi.pemrosesan.models import (
    BerkasDokumen,
    PeranBerkas,
    PekerjaanPemrosesan,
    StatusPekerjaan,
)
from aplikasi.pemrosesan.penyimpanan import hapus_berkas_pekerjaan
from aplikasi.pemrosesan.registri import ambil_alat, parameter_tanpa_rahasia
from aplikasi.riwayat.models import JenisAktivitas, RiwayatAktivitas

pencatat = logging.getLogger("dokuvia.pemrosesan")


def _kunci_tamu(request) -> str:
    """Mengambil kunci tamu dari sesi permintaan."""
    return getattr(request, "kunci_tamu", "") or request.session.get("kunci_tamu", "")


def ambil_pekerjaan_berhak(request, pekerjaan_id) -> PekerjaanPemrosesan:
    """
    Mengambil pekerjaan sekaligus memverifikasi hak akses pemohon.

    Parameter:
        request: Permintaan HTTP.
        pekerjaan_id: ID pekerjaan.

    Hasil:
        Rekaman pekerjaan yang boleh diakses.

    Galat:
        Http404 bila pekerjaan tidak ada atau bukan milik pemohon.
    """
    pekerjaan = get_object_or_404(PekerjaanPemrosesan, pk=pekerjaan_id)

    if not pekerjaan.boleh_diakses_oleh(request.user, _kunci_tamu(request)):
        # Sengaja mengembalikan 404 agar keberadaan pekerjaan tidak bocor.
        raise Http404("Pekerjaan tidak ditemukan.")

    return pekerjaan


def status_pekerjaan(request, pekerjaan_id):
    """Menampilkan halaman status sebuah pekerjaan."""
    pekerjaan = ambil_pekerjaan_berhak(request, pekerjaan_id)
    alat = ambil_alat(pekerjaan.kode_alat)

    berkas_keluaran = list(pekerjaan.berkas.filter(peran=PeranBerkas.KELUARAN).order_by("urutan"))
    berkas_masukan = list(pekerjaan.berkas.filter(peran=PeranBerkas.MASUKAN).order_by("urutan"))

    konteks = {
        "pekerjaan": pekerjaan,
        "alat": alat,
        "berkas_keluaran": berkas_keluaran,
        "berkas_masukan": berkas_masukan,
        "selesai": pekerjaan.status == StatusPekerjaan.SELESAI,
        "gagal": pekerjaan.status == StatusPekerjaan.GAGAL,
        "berjalan": pekerjaan.sedang_berjalan,
        # Nilai rahasia seperti sandi dokumen tidak pernah ditampilkan kembali,
        # termasuk ketika pekerjaan masih berjalan.
        "parameter_tampil": parameter_tanpa_rahasia(alat, pekerjaan.parameter),
        "judul_halaman": f"{pekerjaan.nama_alat}",
        "deskripsi_meta": f"Status pemrosesan {pekerjaan.nama_alat} pada Dokuvia.",
    }
    return render(request, "pemrosesan/status.html", konteks)


def status_sebagian(request, pekerjaan_id):
    """
    Mengembalikan potongan HTML status pekerjaan untuk pembaruan HTMX.

    Bila pekerjaan masih berjalan, respons menyertakan penanda agar
    peramban terus melakukan polling.
    """
    pekerjaan = ambil_pekerjaan_berhak(request, pekerjaan_id)

    berkas_keluaran = list(pekerjaan.berkas.filter(peran=PeranBerkas.KELUARAN).order_by("urutan"))

    balasan = render(
        request,
        "pemrosesan/_status_kartu.html",
        {
            "pekerjaan": pekerjaan,
            "berkas_keluaran": berkas_keluaran,
            "selesai": pekerjaan.status == StatusPekerjaan.SELESAI,
            "gagal": pekerjaan.status == StatusPekerjaan.GAGAL,
            "berjalan": pekerjaan.sedang_berjalan,
        },
    )

    if pekerjaan.sedang_berjalan:
        balasan["HX-Trigger"] = "pekerjaan-berjalan"
    else:
        balasan["HX-Trigger"] = "pekerjaan-selesai"

    return balasan


def status_json(request, pekerjaan_id):
    """Mengembalikan status pekerjaan dalam bentuk JSON."""
    pekerjaan = ambil_pekerjaan_berhak(request, pekerjaan_id)

    return JsonResponse(
        {
            "id": str(pekerjaan.id),
            "kode_alat": pekerjaan.kode_alat,
            "nama_alat": pekerjaan.nama_alat,
            "status": pekerjaan.status,
            "status_label": pekerjaan.get_status_display(),
            "kemajuan": pekerjaan.kemajuan,
            "pesan": pekerjaan.pesan_status,
            "galat": pekerjaan.galat,
            "jumlah_halaman_keluaran": pekerjaan.jumlah_halaman_keluaran,
            "ukuran_keluaran": pekerjaan.ukuran_keluaran,
            "sisa_detik": pekerjaan.sisa_detik,
            "berkas": [
                {
                    "id": str(berkas.id),
                    "nama": berkas.nama_asli,
                    "ukuran": berkas.ukuran_byte,
                    "tipe": berkas.tipe_mime,
                    "tautan": f"/pekerjaan/{pekerjaan.id}/unduh/{berkas.id}/?token={pekerjaan.token_unduh}",
                }
                for berkas in pekerjaan.berkas.filter(peran=PeranBerkas.KELUARAN).order_by("urutan")
            ],
        }
    )


def unduh_berkas(request, pekerjaan_id, berkas_id):
    """
    Mengirim berkas hasil kepada pemilik pekerjaan.

    Parameter:
        pekerjaan_id: ID pekerjaan.
        berkas_id: ID berkas yang diunduh.
    """
    pekerjaan = get_object_or_404(PekerjaanPemrosesan, pk=pekerjaan_id)

    token = request.GET.get("token", "")
    berhak = pekerjaan.boleh_diakses_oleh(request.user, _kunci_tamu(request))

    # Tautan dengan token sah tetap dihormati agar unduhan dapat dibagikan
    # ke pemilik yang sama selama masa simpan berlaku.
    if not berhak and token and token == pekerjaan.token_unduh:
        berhak = True

    if not berhak:
        raise Http404("Berkas tidak ditemukan.")

    if pekerjaan.status == StatusPekerjaan.KEDALUWARSA or pekerjaan.sudah_kedaluwarsa:
        messages.warning(request, "Masa simpan hasil sudah berakhir sehingga berkas telah dihapus.")
        return redirect("pemrosesan:status", pekerjaan_id=pekerjaan.id)

    berkas = get_object_or_404(BerkasDokumen, pk=berkas_id, pekerjaan=pekerjaan)

    jalur = Path(berkas.jalur_lengkap)
    if not jalur.is_file():
        messages.error(request, "Berkas fisik tidak ditemukan pada penyimpanan.")
        return redirect("pemrosesan:status", pekerjaan_id=pekerjaan.id)

    RiwayatAktivitas.catat(
        pengguna=request.user,
        kunci_tamu=_kunci_tamu(request),
        jenis=JenisAktivitas.UNDUH,
        kode_alat=pekerjaan.kode_alat,
        nama_alat=pekerjaan.nama_alat,
        keterangan=f"Mengunduh {berkas.nama_asli}",
        pekerjaan=pekerjaan,
        alamat_ip=request.META.get("REMOTE_ADDR"),
    )

    return FileResponse(
        jalur.open("rb"),
        as_attachment=True,
        filename=berkas.nama_asli,
        content_type=berkas.tipe_mime or "application/octet-stream",
    )


@require_POST
def hapus_pekerjaan(request, pekerjaan_id):
    """Menghapus pekerjaan beserta seluruh berkasnya."""
    pekerjaan = ambil_pekerjaan_berhak(request, pekerjaan_id)

    hapus_berkas_pekerjaan(pekerjaan)
    pekerjaan.delete()

    messages.success(request, "Pekerjaan dan berkasnya sudah dihapus.")

    tujuan = request.POST.get("berikutnya") or ""
    if tujuan and url_has_allowed_host_and_scheme(tujuan, allowed_hosts={request.get_host()}):
        return redirect(tujuan)

    return redirect("riwayat:daftar")


@require_POST
def batalkan_pekerjaan(request, pekerjaan_id):
    """Membatalkan pekerjaan yang belum selesai diproses."""
    pekerjaan = ambil_pekerjaan_berhak(request, pekerjaan_id)

    if not pekerjaan.sedang_berjalan:
        messages.info(request, "Pekerjaan ini sudah selesai dan tidak dapat dibatalkan.")
        return redirect("pemrosesan:status", pekerjaan_id=pekerjaan.id)

    pekerjaan.tandai_dibatalkan()
    messages.info(request, "Pekerjaan dibatalkan.")

    return redirect("pemrosesan:status", pekerjaan_id=pekerjaan.id)
