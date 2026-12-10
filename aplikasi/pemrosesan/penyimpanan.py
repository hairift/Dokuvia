"""
Penyimpanan berkas dan validasi unggahan.

Semua berkas yang masuk diperlakukan sebagai tidak tepercaya. Modul ini
memeriksa ekstensi, tanda tangan biner (magic bytes), ukuran, dan jumlah
berkas sebelum berkas disimpan dengan nama internal acak.
"""

from __future__ import annotations

import uuid
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import UploadedFile
from django.utils import timezone

from aplikasi.pemrosesan.konteks import GalatPemrosesan
from aplikasi.pemrosesan.models import BerkasDokumen, PeranBerkas, PekerjaanPemrosesan
from aplikasi.pemrosesan.registri import JENIS_MASUKAN, Alat

# Tanda tangan biner yang dikenali untuk setiap keluarga format.
TANDA_TANGAN = {
    "pdf": (b"%PDF-",),
    "png": (b"\x89PNG\r\n\x1a\n",),
    "jpg": (b"\xff\xd8\xff",),
    "gif": (b"GIF87a", b"GIF89a"),
    "bmp": (b"BM",),
    "tiff": (b"II*\x00", b"MM\x00*"),
    "zip": (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"),
    "rtf": (b"{\\rtf",),
    "der": (b"\x30\x82", b"\x30\x83", b"\x30\x81"),
}

EKSTENSI_KE_TANDA = {
    ".pdf": ("pdf",),
    ".png": ("png",),
    ".jpg": ("jpg",),
    ".jpeg": ("jpg",),
    ".gif": ("gif",),
    ".bmp": ("bmp",),
    ".tif": ("tiff",),
    ".tiff": ("tiff",),
    ".webp": ("webp",),
    ".docx": ("zip",),
    ".xlsx": ("zip",),
    ".pptx": ("zip",),
    ".odt": ("zip",),
    ".ods": ("zip",),
    ".odp": ("zip",),
    ".doc": ("ole",),
    ".xls": ("ole",),
    ".ppt": ("ole",),
    ".rtf": ("rtf",),
    ".p12": ("der",),
    ".pfx": ("der",),
}

MIME_UMUM = {
    "pdf": "application/pdf",
    "png": "image/png",
    "jpg": "image/jpeg",
    "gif": "image/gif",
    "bmp": "image/bmp",
    "tiff": "image/tiff",
    "webp": "image/webp",
}


def baca_kepala(jalur: Path, jumlah: int = 16) -> bytes:
    """Membaca beberapa byte pertama sebuah berkas."""
    with Path(jalur).open("rb") as berkas:
        return berkas.read(jumlah)


def deteksi_tipe(jalur: Path) -> str:
    """
    Mendeteksi tipe berkas berdasarkan tanda tangan biner.

    Parameter:
        jalur: Lokasi berkas yang diperiksa.

    Hasil:
        Nama tipe internal, misalnya "pdf", "png", "zip", atau "teks".
    """
    kepala = baca_kepala(jalur, 16)

    for tipe, daftar_tanda in TANDA_TANGAN.items():
        for tanda in daftar_tanda:
            if kepala.startswith(tanda):
                return tipe

    # WebP memerlukan pemeriksaan lanjutan karena diawali RIFF.
    if kepala.startswith(b"RIFF"):
        kepala_penuh = baca_kepala(jalur, 16)
        if kepala_penuh[8:12] == b"WEBP":
            return "webp"

    # Format OLE (Office lama) diawali tanda khusus.
    if kepala.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        return "ole"

    # Periksa apakah berkas dapat dibaca sebagai teks UTF-8.
    try:
        with Path(jalur).open("rb") as berkas:
            potongan = berkas.read(4096)
        potongan.decode("utf-8")
        return "teks"
    except (UnicodeDecodeError, OSError):
        return "tidak_dikenal"


def validasi_berkas(berkas: UploadedFile, alat: Alat) -> None:
    """
    Memvalidasi satu berkas unggahan sebelum disimpan.

    Parameter:
        berkas: Berkas yang diunggah.
        alat: Definisi alat yang akan memproses berkas.

    Galat:
        GalatPemrosesan bila berkas tidak memenuhi syarat.
    """
    nama = (berkas.name or "").strip()
    if not nama:
        raise GalatPemrosesan("Setiap berkas harus memiliki nama.")

    ekstensi = Path(nama).suffix.lower()
    if not ekstensi:
        raise GalatPemrosesan(f"Berkas '{nama}' tidak memiliki ekstensi yang dikenali.")

    # Kumpulkan ekstensi yang diizinkan untuk alat ini.
    ekstensi_diizinkan: set[str] = set()
    batas_mb = 0
    for jenis in alat.masukan:
        informasi = JENIS_MASUKAN.get(jenis, {})
        ekstensi_diizinkan.update(informasi.get("ekstensi", ()))
        batas_mb = max(batas_mb, informasi.get("batas_mb", 50))

    if ekstensi not in ekstensi_diizinkan:
        daftar = ", ".join(sorted(ekstensi_diizinkan))
        raise GalatPemrosesan(
            f"Berkas '{nama}' berjenis {ekstensi} tidak didukung alat ini. Format yang diterima: {daftar}."
        )

    ukuran = berkas.size or 0
    if ukuran == 0:
        raise GalatPemrosesan(f"Berkas '{nama}' kosong.")

    batas_byte = min(batas_mb * 1024 * 1024, settings.BATAS_UKURAN_BERKAS)
    if ukuran > batas_byte:
        raise GalatPemrosesan(
            f"Berkas '{nama}' berukuran {ukuran / (1024 * 1024):.1f} MB, "
            f"melebihi batas {batas_byte / (1024 * 1024):.0f} MB."
        )

    # Periksa tanda tangan biner agar ekstensi palsu tidak lolos.
    posisi_awal = berkas.tell() if hasattr(berkas, "tell") else 0
    kepala = berkas.read(16)
    try:
        berkas.seek(posisi_awal)
    except (AttributeError, OSError):
        pass

    tipe_diharapkan = EKSTENSI_KE_TANDA.get(ekstensi)
    if tipe_diharapkan:
        cocok = False
        for tipe in tipe_diharapkan:
            for tanda in TANDA_TANGAN.get(tipe, ()):
                if kepala.startswith(tanda):
                    cocok = True
                    break
            if cocok:
                break

        # WebP dan format teks memiliki pola khusus.
        if not cocok and ekstensi == ".webp" and kepala.startswith(b"RIFF"):
            cocok = True

        if not cocok:
            raise GalatPemrosesan(
                f"Isi berkas '{nama}' tidak sesuai dengan ekstensinya. "
                "Berkas mungkin rusak atau sengaja disamarkan."
            )


def validasi_kumpulan(daftar_berkas: list[UploadedFile], alat: Alat) -> None:
    """
    Memvalidasi seluruh berkas dalam satu permintaan.

    Parameter:
        daftar_berkas: Daftar berkas yang diunggah.
        alat: Definisi alat yang akan dijalankan.
    """
    jumlah = len(daftar_berkas)

    if jumlah < alat.minimal_berkas:
        if alat.minimal_berkas == 1:
            raise GalatPemrosesan("Unggah minimal satu berkas untuk diproses.")
        raise GalatPemrosesan(
            f"Alat ini membutuhkan minimal {alat.minimal_berkas} berkas. "
            f"Anda mengunggah {jumlah} berkas."
        )

    if jumlah > alat.maksimal_berkas:
        raise GalatPemrosesan(
            f"Alat ini menerima maksimal {alat.maksimal_berkas} berkas sekaligus."
        )

    total = 0
    for berkas in daftar_berkas:
        validasi_berkas(berkas, alat)
        total += berkas.size or 0

    if total > settings.BATAS_TOTAL_UNGGAHAN:
        raise GalatPemrosesan(
            f"Total ukuran berkas {total / (1024 * 1024):.1f} MB melebihi batas "
            f"{settings.BATAS_TOTAL_UNGGAHAN / (1024 * 1024):.0f} MB."
        )


def simpan_unggahan(
    berkas: UploadedFile,
    pekerjaan: PekerjaanPemrosesan,
    urutan: int = 0,
    peran: str = PeranBerkas.MASUKAN,
) -> BerkasDokumen:
    """
    Menyimpan berkas unggahan ke penyimpanan internal dengan nama acak.

    Parameter:
        berkas: Berkas yang diunggah.
        pekerjaan: Pekerjaan pemilik berkas.
        urutan: Urutan berkas dalam pekerjaan.
        peran: Peran berkas, masukan atau keluaran.

    Hasil:
        Rekaman BerkasDokumen yang sudah tersimpan.
    """
    from aplikasi.pemrosesan.layanan import dasar

    nama_aman = dasar.nama_berkas_aman(berkas.name, "dokumen")
    _, ekstensi = dasar.pecah_nama_berkas(nama_aman)
    nama_simpanan = f"{uuid.uuid4().hex}{ekstensi.lower()}"

    subdirektori = timezone.now().strftime("%Y/%m")
    jalur_relatif = f"{peran}/{subdirektori}/{nama_simpanan}"
    jalur_tujuan = Path(settings.MEDIA_ROOT) / jalur_relatif
    jalur_tujuan.parent.mkdir(parents=True, exist_ok=True)

    with jalur_tujuan.open("wb") as tujuan:
        for potongan in berkas.chunks():
            tujuan.write(potongan)

    tipe = deteksi_tipe(jalur_tujuan)
    ukuran = jalur_tujuan.stat().st_size
    jumlah_halaman = 0

    if ekstensi.lower() == ".pdf":
        try:
            jumlah_halaman = dasar.jumlah_halaman(jalur_tujuan)
        except GalatPemrosesan:
            jumlah_halaman = 0

    return BerkasDokumen.objects.create(
        pekerjaan=pekerjaan,
        peran=peran,
        nama_asli=nama_aman,
        nama_simpanan=nama_simpanan,
        jalur_relatif=jalur_relatif,
        ukuran_byte=ukuran,
        tipe_mime=MIME_UMUM.get(tipe, berkas.content_type or "application/octet-stream"),
        hash_sha256=dasar.hitung_sidik_berkas(jalur_tujuan),
        jumlah_halaman=jumlah_halaman,
        urutan=urutan,
    )


def hapus_berkas_pekerjaan(pekerjaan: PekerjaanPemrosesan) -> int:
    """
    Menghapus seluruh berkas fisik milik sebuah pekerjaan.

    Parameter:
        pekerjaan: Pekerjaan yang berkasnya akan dihapus.

    Hasil:
        Jumlah berkas fisik yang berhasil dihapus.
    """
    jumlah = 0
    for berkas in pekerjaan.berkas.all():
        jalur = berkas.jalur_lengkap
        if jalur.is_file():
            berkas.hapus_berkas_fisik()
            jumlah += 1

    # Bersihkan direktori keluaran pekerjaan bila sudah kosong.
    direktori = Path(settings.MEDIA_ROOT) / "keluaran" / str(pekerjaan.id)
    if direktori.is_dir():
        try:
            for sisa in direktori.iterdir():
                if sisa.is_file():
                    sisa.unlink()
            direktori.rmdir()
        except OSError:
            pass

    return jumlah


def perpanjang_masa_simpan(pekerjaan: PekerjaanPemrosesan, menit: int) -> None:
    """Memperpanjang masa simpan berkas sebuah pekerjaan."""
    pekerjaan.kedaluwarsa_pada = timezone.now() + timedelta(minutes=menit)
    pekerjaan.save(update_fields=["kedaluwarsa_pada"])
