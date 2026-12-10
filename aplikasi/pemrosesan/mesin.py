"""
Mesin pemrosesan Dokuvia.

Mesin ini menjalankan satu pekerjaan dari awal sampai akhir: menyiapkan
konteks, memanggil layanan alat, memindahkan berkas hasil ke penyimpanan
permanen, membuat rekaman berkas, dan memperbarui status pekerjaan.
"""

from __future__ import annotations

import logging
import shutil
import tempfile
import uuid
import zipfile
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.models import (
    BerkasDokumen,
    PeranBerkas,
    PekerjaanPemrosesan,
    StatusPekerjaan,
)
from aplikasi.pemrosesan.registri import (
    ambil_alat,
    ambil_layanan,
    nama_parameter_rahasia,
)

pencatat = logging.getLogger("dokuvia.pemrosesan")

MIME_KELUARAN = {
    "pdf": "application/pdf",
    "zip": "application/zip",
    "txt": "text/plain",
    "md": "text/markdown",
    "json": "application/json",
    "html": "text/html",
    "csv": "text/csv",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "log": "text/plain",
}


def jalankan_pekerjaan(pekerjaan_id) -> None:
    """
    Menjalankan satu pekerjaan pemrosesan sampai selesai.

    Fungsi ini aman dipanggil dari thread pekerja maupun dari tugas Celery.
    Seluruh galat ditangkap dan dicatat pada rekaman pekerjaan sehingga
    pengguna memperoleh pesan yang jelas.

    Parameter:
        pekerjaan_id: ID pekerjaan yang akan dijalankan.
    """
    try:
        pekerjaan = PekerjaanPemrosesan.objects.select_related("pengguna").get(
            pk=pekerjaan_id
        )
    except PekerjaanPemrosesan.DoesNotExist:
        pencatat.warning("Pekerjaan %s tidak ditemukan.", pekerjaan_id)
        return

    if pekerjaan.status in {
        StatusPekerjaan.SELESAI,
        StatusPekerjaan.GAGAL,
        StatusPekerjaan.DIBATALKAN,
    }:
        return

    pekerjaan.tandai_mulai()
    direktori_kerja = Path(tempfile.mkdtemp(prefix=f"dokuvia-{pekerjaan.id}-"))

    try:
        _eksekusi(pekerjaan, direktori_kerja)
    except GalatPemrosesan as galat:
        pencatat.info("Pekerjaan %s gagal: %s", pekerjaan.id, galat)
        pekerjaan.tandai_gagal(str(galat))
    except Exception as galat:  # noqa: BLE001 - galat tak terduga harus tercatat
        pencatat.exception("Pekerjaan %s mengalami galat tak terduga.", pekerjaan.id)
        pekerjaan.tandai_gagal(
            "Terjadi kesalahan tak terduga saat memproses dokumen. "
            "Coba lagi, dan hubungi administrator bila masalah berlanjut."
        )
        _catat_galat_internal(pekerjaan, galat)
    finally:
        shutil.rmtree(direktori_kerja, ignore_errors=True)

        # Sandi dokumen hanya diperlukan selama pemrosesan berlangsung. Setelah
        # pekerjaan selesai, nilainya dihapus dari basis data agar tidak
        # tersimpan lebih lama dari yang diperlukan.
        _bersihkan_parameter_rahasia(pekerjaan)


def _bersihkan_parameter_rahasia(pekerjaan: PekerjaanPemrosesan) -> None:
    """
    Menghapus nilai parameter rahasia dari rekaman pekerjaan.

    Parameter:
        pekerjaan: Rekaman pekerjaan yang sudah selesai diproses.
    """
    try:
        alat = ambil_alat(pekerjaan.kode_alat)
        rahasia = set(nama_parameter_rahasia(alat))
        if not rahasia:
            return

        parameter = dict(pekerjaan.parameter or {})
        if not rahasia.intersection(parameter):
            return

        for kunci in rahasia:
            parameter.pop(kunci, None)

        PekerjaanPemrosesan.objects.filter(pk=pekerjaan.pk).update(parameter=parameter)
        pekerjaan.parameter = parameter
    except Exception as galat:  # noqa: BLE001 - pembersihan tidak boleh menggagalkan alur
        pencatat.warning("Parameter rahasia gagal dibersihkan: %s", type(galat).__name__)


def _catat_galat_internal(pekerjaan: PekerjaanPemrosesan, galat: Exception) -> None:
    """Menyimpan jejak galat internal pada catatan audit untuk penelusuran."""
    from aplikasi.inti.models import CatatanAudit

    try:
        CatatanAudit.objects.create(
            pengguna=pekerjaan.pengguna,
            jenis_aksi="keamanan",
            objek=f"pekerjaan:{pekerjaan.id}",
            keterangan="Galat internal saat pemrosesan dokumen.",
            data={"jenis_galat": type(galat).__name__, "pesan": str(galat)[:500]},
        )
    except Exception:  # noqa: BLE001 - pencatatan audit tidak boleh menggagalkan alur
        pass


def _eksekusi(pekerjaan: PekerjaanPemrosesan, direktori_kerja: Path) -> None:
    """
    Menjalankan inti pemrosesan untuk satu pekerjaan.

    Parameter:
        pekerjaan: Rekaman pekerjaan.
        direktori_kerja: Direktori sementara khusus pekerjaan ini.
    """
    alat = ambil_alat(pekerjaan.kode_alat)
    if alat is None:
        raise GalatPemrosesan("Alat yang diminta tidak tersedia pada versi aplikasi ini.")

    layanan = ambil_layanan(pekerjaan.kode_alat)
    if layanan is None:
        raise GalatPemrosesan("Layanan pemrosesan untuk alat ini belum tersedia.")

    berkas_masukan = list(pekerjaan.berkas.filter(peran=PeranBerkas.MASUKAN).order_by("urutan"))
    if not berkas_masukan:
        raise GalatPemrosesan("Tidak ada berkas masukan pada pekerjaan ini.")

    direktori_keluaran = direktori_kerja / "keluaran"
    direktori_keluaran.mkdir(parents=True, exist_ok=True)

    def pelapor(persen: int, pesan: str = "") -> None:
        pekerjaan.perbarui_kemajuan(persen, pesan)

    konteks = KonteksPemrosesan(
        pekerjaan=pekerjaan,
        berkas_masukan=berkas_masukan,
        parameter=pekerjaan.parameter or {},
        direktori_kerja=direktori_kerja,
        direktori_keluaran=direktori_keluaran,
        pelapor=pelapor,
    )

    konteks.laporkan(4, "Menyiapkan dokumen")
    layanan(konteks)

    # Simpan pesan terakhir dari layanan sebelum tahap verifikasi menimpanya.
    pesan_layanan = konteks.pesan_terakhir
    konteks.laporkan(92, "Memverifikasi berkas hasil")

    if not konteks.ada_keluaran:
        raise GalatPemrosesan("Alat tidak menghasilkan berkas apa pun.")

    _simpan_keluaran(pekerjaan, konteks.keluaran, pesan_layanan)


def _simpan_keluaran(
    pekerjaan: PekerjaanPemrosesan, daftar_keluaran, pesan_akhir: str = ""
) -> None:
    """
    Memindahkan berkas hasil ke penyimpanan permanen dan mencatatnya.

    Bila hasil lebih dari satu berkas, satu arsip ZIP tambahan dibuat agar
    pengguna dapat mengunduh semuanya sekaligus.
    """
    direktori_tujuan = Path(settings.MEDIA_ROOT) / "keluaran" / str(pekerjaan.id)
    direktori_tujuan.mkdir(parents=True, exist_ok=True)

    total_ukuran = 0
    halaman_terbanyak = 0
    jumlah_berkas = len(daftar_keluaran)

    with transaction.atomic():
        for urutan, keluaran in enumerate(daftar_keluaran):
            nama_aman = dasar.nama_berkas_aman(keluaran.nama, f"hasil-{urutan + 1}.pdf")
            jalur_tujuan = direktori_tujuan / nama_aman

            # Hindari penimpaan bila nama berkas sama.
            if jalur_tujuan.exists():
                akar, ekstensi = dasar.pecah_nama_berkas(nama_aman)
                jalur_tujuan = direktori_tujuan / f"{akar}-{urutan + 1}{ekstensi}"

            shutil.move(str(keluaran.jalur), str(jalur_tujuan))
            ukuran = jalur_tujuan.stat().st_size
            total_ukuran += ukuran

            ekstensi = jalur_tujuan.suffix.lower().lstrip(".")
            jumlah_halaman = keluaran.jumlah_halaman

            if ekstensi == "pdf":
                jumlah_terbaca = dasar.verifikasi_pdf(jalur_tujuan)
                jumlah_halaman = jumlah_terbaca or keluaran.jumlah_halaman
                halaman_terbanyak = max(halaman_terbanyak, jumlah_halaman)

            BerkasDokumen.objects.create(
                pekerjaan=pekerjaan,
                peran=PeranBerkas.KELUARAN,
                nama_asli=nama_aman,
                nama_simpanan=f"{uuid.uuid4().hex[:12]}-{nama_aman}",
                jalur_relatif=str(jalur_tujuan.relative_to(settings.MEDIA_ROOT)).replace("\\", "/"),
                ukuran_byte=ukuran,
                tipe_mime=MIME_KELUARAN.get(ekstensi, "application/octet-stream"),
                hash_sha256=dasar.hitung_sidik_berkas(jalur_tujuan),
                jumlah_halaman=jumlah_halaman,
                urutan=urutan,
            )

        # Buat arsip ZIP bila hasil terdiri atas beberapa berkas.
        if jumlah_berkas > 1:
            akar, _ = dasar.pecah_nama_berkas(pekerjaan.nama_alat or "hasil")
            nama_zip = f"{dasar.nama_berkas_aman(akar, 'hasil')}-semua-berkas.zip"
            jalur_zip = direktori_tujuan / nama_zip

            with zipfile.ZipFile(jalur_zip, "w", compression=zipfile.ZIP_DEFLATED) as arsip:
                for berkas in pekerjaan.berkas.filter(peran=PeranBerkas.KELUARAN):
                    if berkas.nama_asli != nama_zip and berkas.jalur_lengkap.is_file():
                        arsip.write(berkas.jalur_lengkap, arcname=berkas.nama_asli)

            ukuran_zip = jalur_zip.stat().st_size
            BerkasDokumen.objects.create(
                pekerjaan=pekerjaan,
                peran=PeranBerkas.KELUARAN,
                nama_asli=nama_zip,
                nama_simpanan=f"{uuid.uuid4().hex[:12]}-{nama_zip}",
                jalur_relatif=str(jalur_zip.relative_to(settings.MEDIA_ROOT)).replace("\\", "/"),
                ukuran_byte=ukuran_zip,
                tipe_mime="application/zip",
                hash_sha256=dasar.hitung_sidik_berkas(jalur_zip),
                urutan=99,
            )

        pekerjaan.tandai_selesai(
            ukuran_keluaran=total_ukuran,
            jumlah_halaman=halaman_terbanyak,
            pesan=pesan_akhir,
        )


def pekerjaan_tertunda_untuk(pekerjaan: PekerjaanPemrosesan) -> bool:
    """Menandakan apakah pekerjaan masih menunggu atau dalam antrean."""
    return pekerjaan.status in {StatusPekerjaan.MENUNGGU, StatusPekerjaan.ANTREAN}


def tandai_pekerjaan_macet(batas_menit: int = 30) -> int:
    """
    Menandai pekerjaan yang berjalan terlalu lama sebagai gagal.

    Parameter:
        batas_menit: Batas waktu wajar sebuah pekerjaan berjalan.

    Hasil:
        Jumlah pekerjaan yang ditandai gagal.
    """
    from datetime import timedelta

    batas = timezone.now() - timedelta(minutes=batas_menit)
    macet = PekerjaanPemrosesan.objects.filter(
        status=StatusPekerjaan.DIPROSES, dimulai_pada__lt=batas
    )

    jumlah = 0
    for pekerjaan in macet:
        pekerjaan.tandai_gagal(
            "Pemrosesan melewati batas waktu dan dihentikan oleh sistem. Silakan coba lagi."
        )
        jumlah += 1

    return jumlah
