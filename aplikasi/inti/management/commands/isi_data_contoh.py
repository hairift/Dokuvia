"""
Perintah manajemen untuk mengisi data contoh.

Data contoh berguna untuk meninjau tampilan dasbor, riwayat, dan ruang kerja
tanpa harus mengunggah dokumen secara manual. Seluruh dokumen yang dibuat
adalah dokumen PDF sederhana yang dihasilkan saat perintah dijalankan.

Contoh pemakaian:
    python manage.py isi_data_contoh
    python manage.py isi_data_contoh --surel demo@dokuvia.app
    python manage.py isi_data_contoh --bersihkan
"""

from __future__ import annotations

import io
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from aplikasi.pemrosesan.mesin import jalankan_pekerjaan
from aplikasi.pemrosesan.models import (
    BerkasDokumen,
    PeranBerkas,
    PekerjaanPemrosesan,
    StatusPekerjaan,
)
from aplikasi.pemrosesan.penyimpanan import simpan_unggahan
from aplikasi.pemrosesan.registri import ambil_alat
from aplikasi.riwayat.models import JenisAktivitas, RiwayatAktivitas
from aplikasi.ruang_kerja.models import DokumenRuangKerja

Pengguna = get_user_model()

SANDI_CONTOH = "DokuviaDemo2026"

# Alat contoh yang dijalankan agar dasbor dan riwayat terisi.
CONTOH_PEKERJAAN = [
    ("gabung-pdf", {"daftar_isi": True, "tambah_pemisah": False}, 2),
    ("kompres-pdf", {"tingkat": "seimbang"}, 1),
    ("nomor-halaman", {"format": "angka_total", "posisi": "tengah_bawah"}, 1),
    ("watermark", {"teks": "CONTOH", "miring": True, "opasitas": 30}, 1),
]


def buat_pdf_contoh(judul: str, jumlah_halaman: int = 2) -> bytes:
    """
    Membuat dokumen PDF sederhana untuk data contoh.

    Parameter:
        judul: Judul yang ditulis pada setiap halaman.
        jumlah_halaman: Banyaknya halaman.

    Hasil:
        Isi berkas PDF dalam bentuk byte.
    """
    penampung = io.BytesIO()
    dokumen = canvas.Canvas(penampung, pagesize=A4)
    lebar, tinggi = A4

    for nomor in range(jumlah_halaman):
        dokumen.setFont("Helvetica-Bold", 20)
        dokumen.drawString(72, tinggi - 100, f"{judul} {nomor + 1}")

        dokumen.setFont("Helvetica", 11)
        dokumen.drawString(72, tinggi - 130, "Dokumen contoh yang dibuat oleh Dokuvia.")
        dokumen.drawString(72, tinggi - 150, "Isi dokumen ini hanya untuk keperluan demonstrasi.")
        dokumen.drawString(72, tinggi - 170, "Silakan hapus melalui panel administrasi.")

        dokumen.showPage()

    dokumen.save()
    return penampung.getvalue()


class Command(BaseCommand):
    """Mengisi basis data dengan pengguna dan pekerjaan contoh."""

    help = "Membuat pengguna contoh beserta pekerjaan, riwayat, dan dokumen ruang kerja."

    def add_arguments(self, parser):
        parser.add_argument(
            "--surel",
            default="demo@dokuvia.app",
            help="Alamat surel pengguna contoh yang akan dibuat.",
        )
        parser.add_argument(
            "--sandi",
            default=SANDI_CONTOH,
            help="Sandi pengguna contoh.",
        )
        parser.add_argument(
            "--bersihkan",
            action="store_true",
            help="Hapus data contoh yang sudah ada sebelum membuat yang baru.",
        )

    def handle(self, *args, **opsi):
        surel = opsi["surel"].strip().lower()

        pengguna = Pengguna.objects.filter(surel=surel).first()

        if pengguna and opsi["bersihkan"]:
            jumlah_pekerjaan = PekerjaanPemrosesan.objects.filter(pengguna=pengguna).count()
            PekerjaanPemrosesan.objects.filter(pengguna=pengguna).delete()
            DokumenRuangKerja.objects.filter(pengguna=pengguna).delete()
            RiwayatAktivitas.objects.filter(pengguna=pengguna).delete()
            self.stdout.write(
                self.style.WARNING(f"Data lama dihapus: {jumlah_pekerjaan} pekerjaan.")
            )

        if pengguna is None:
            pengguna = Pengguna.objects.create_user(
                surel=surel,
                nama_pengguna=surel.split("@")[0],
                nama_lengkap="Pengguna Contoh Dokuvia",
                sandi=opsi["sandi"],
                setuju_syarat=True,
                surel_terverifikasi=True,
            )
            self.stdout.write(self.style.SUCCESS(f"Pengguna contoh dibuat: {surel}"))
        else:
            self.stdout.write(f"Memakai pengguna yang sudah ada: {surel}")

        # Profil dibuat otomatis melalui sinyal, tetapi dipastikan ada.
        profil = getattr(pengguna, "profil", None)
        if profil is not None:
            profil.nama_tampilan = "Pengguna Contoh"
            profil.institusi = "Dokuvia"
            profil.jabatan = "Demonstrasi"
            profil.save(update_fields=["nama_tampilan", "institusi", "jabatan"])

        pekerjaan_dibuat: list[PekerjaanPemrosesan] = []

        for kode, parameter, jumlah_berkas in CONTOH_PEKERJAAN:
            alat = ambil_alat(kode)
            if alat is None:
                self.stdout.write(self.style.WARNING(f"Alat {kode} tidak dikenal, dilewati."))
                continue

            with transaction.atomic():
                pekerjaan = PekerjaanPemrosesan.objects.create(
                    pengguna=pengguna,
                    kode_alat=alat.kode,
                    nama_alat=alat.nama,
                    kategori_alat=alat.kategori,
                    parameter=parameter,
                    kedaluwarsa_pada=timezone.now() + timedelta(days=7),
                )

                for urutan in range(jumlah_berkas):
                    isi = buat_pdf_contoh(f"Dokumen Contoh {urutan + 1}", 2)
                    simpan_unggahan(
                        SimpleUploadedFile(f"contoh-{urutan + 1}.pdf", isi),
                        pekerjaan,
                        urutan=urutan,
                    )

                pekerjaan.ukuran_masukan = sum(
                    berkas.ukuran_byte for berkas in pekerjaan.berkas.all()
                )
                pekerjaan.jumlah_halaman_masukan = sum(
                    berkas.jumlah_halaman for berkas in pekerjaan.berkas.all()
                )
                pekerjaan.save(update_fields=["ukuran_masukan", "jumlah_halaman_masukan"])

            jalankan_pekerjaan(pekerjaan.id)
            pekerjaan.refresh_from_db()

            if pekerjaan.status == StatusPekerjaan.SELESAI:
                pekerjaan_dibuat.append(pekerjaan)
                self.stdout.write(f"  {alat.nama}: selesai")
            else:
                self.stdout.write(
                    self.style.WARNING(f"  {alat.nama}: {pekerjaan.pesan_status}")
                )

            RiwayatAktivitas.objects.create(
                pengguna=pengguna,
                jenis=JenisAktivitas.PEMROSESAN,
                kode_alat=alat.kode,
                nama_alat=alat.nama,
                keterangan=f"Menjalankan {alat.nama}",
                pekerjaan=pekerjaan,
            )

        # Simpan satu hasil ke ruang kerja agar halaman ruang kerja terisi.
        if pekerjaan_dibuat:
            sumber = pekerjaan_dibuat[0]
            berkas = BerkasDokumen.objects.filter(
                pekerjaan=sumber, peran=PeranBerkas.KELUARAN
            ).first()

            if berkas is not None:
                DokumenRuangKerja.objects.get_or_create(
                    pengguna=pengguna,
                    berkas=berkas,
                    defaults={
                        "nama_tampilan": "Dokumen gabungan contoh",
                        "catatan": "Contoh dokumen yang disimpan ke ruang kerja.",
                        "label": "contoh",
                        "favorit": True,
                    },
                )
                self.stdout.write("  Ruang kerja: 1 dokumen disimpan")

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Data contoh siap dipakai."))
        self.stdout.write(f"  Surel : {surel}")
        self.stdout.write(f"  Sandi : {opsi['sandi']}")
        self.stdout.write("  Segera ubah sandi bila akun ini dipakai di lingkungan nyata.")
