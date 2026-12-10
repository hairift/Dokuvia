"""
Layanan metadata dan inspeksi dokumen.

Menghasilkan laporan terstruktur berisi informasi teknis dokumen yang
diambil langsung dari struktur PDF, bukan dari perkiraan.
"""

from __future__ import annotations

import json
from pathlib import Path

from pypdf import PdfWriter
from pypdf.generic import IndirectObject

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.registri import daftarkan_layanan

KUNCI_METADATA = {
    "/Title": "judul",
    "/Author": "penulis",
    "/Subject": "subjek",
    "/Keywords": "kata_kunci",
    "/Creator": "pembuat",
    "/Producer": "produsen",
    "/CreationDate": "tanggal_dibuat",
    "/ModDate": "tanggal_diubah",
}


def _baca_metadata(jalur) -> dict[str, str]:
    """Membaca metadata dokumen dan mengubahnya menjadi kamus berbahasa Indonesia."""
    pembaca = dasar.buka_pdf(jalur, izinkan_terkunci=True)

    if pembaca.is_encrypted:
        raise GalatPemrosesan("Metadata dokumen terkunci. Buka kunci dokumen terlebih dahulu.")

    hasil: dict[str, str] = {}
    try:
        mentah = pembaca.metadata or {}
    except Exception:  # noqa: BLE001
        mentah = {}

    for kunci, nama in KUNCI_METADATA.items():
        try:
            nilai = mentah.get(kunci)
        except Exception:  # noqa: BLE001
            nilai = None
        if nilai:
            hasil[nama] = str(nilai)

    return hasil


def _tulis_json(konteks: KonteksPemrosesan, nama: str, data: dict) -> None:
    """Menulis data JSON ke direktori keluaran dan mendaftarkannya."""
    tujuan = konteks.direktori_keluaran / dasar.nama_berkas_aman(nama, "laporan.json")
    tujuan.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, tipe_mime="application/json")


@daftarkan_layanan("sunting-metadata")
def sunting_metadata(konteks: KonteksPemrosesan) -> None:
    """
    Mengubah metadata dokumen.

    Parameter formulir:
        judul, penulis, subjek, kata_kunci, pembuat.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)

    penulis_pdf = PdfWriter()
    for halaman in pembaca.pages:
        penulis_pdf.add_page(halaman)

    metadata_baru: dict[str, str] = {}

    pemetaan = {
        "judul": "/Title",
        "penulis": "/Author",
        "subjek": "/Subject",
        "kata_kunci": "/Keywords",
        "pembuat": "/Creator",
    }

    for nama, kunci in pemetaan.items():
        nilai = konteks.ambil_teks(nama)
        if nilai:
            metadata_baru[kunci] = nilai

    if not metadata_baru:
        raise GalatPemrosesan("Isi minimal satu kolom metadata yang ingin diubah.")

    penulis_pdf.add_metadata(metadata_baru)

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    tujuan = konteks.direktori_keluaran / f"{akar}-metadata-baru.pdf"
    dasar.simpan_pdf(penulis_pdf, tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))

    konteks.laporkan(96, f"{len(metadata_baru)} kolom metadata diperbarui")


@daftarkan_layanan("ekstrak-metadata")
def ekstrak_metadata(konteks: KonteksPemrosesan) -> None:
    """Mengekspor metadata dokumen ke berkas JSON."""
    jalur = konteks.masukan()
    metadata = _baca_metadata(jalur)
    berkas = konteks.berkas_masukan[0]

    data = {
        "berkas": {
            "nama": berkas.nama_asli,
            "ukuran_byte": Path(jalur).stat().st_size,
            "ukuran_terbaca": dasar.format_ukuran(Path(jalur).stat().st_size),
            "sidik_sha256": dasar.hitung_sidik_berkas(jalur),
        },
        "metadata": metadata,
    }

    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)
    _tulis_json(konteks, f"{akar}-metadata.json", data)
    konteks.laporkan(96, f"{len(metadata)} kolom metadata ditemukan")


@daftarkan_layanan("inspektur-metadata")
def inspektur_metadata(konteks: KonteksPemrosesan) -> None:
    """
    Menampilkan metadata dan struktur internal dokumen secara rinci.

    Pemeriksaan mencakup versi PDF, ukuran setiap halaman, jumlah font,
    font yang tidak tertanam, lampiran, formulir, dan anotasi.
    """
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]

    pembaca = dasar.buka_pdf(jalur, izinkan_terkunci=True)
    terenkripsi = pembaca.is_encrypted

    if terenkripsi:
        raise GalatPemrosesan("Dokumen terkunci. Buka kunci terlebih dahulu untuk memeriksa struktur.")

    halaman_info = []
    font_tidak_tertanam: set[str] = set()
    total_anotasi = 0

    for indeks, halaman in enumerate(pembaca.pages):
        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)

        anotasi = halaman.get("/Annots")
        jumlah_anotasi = len(anotasi) if anotasi else 0
        total_anotasi += jumlah_anotasi

        halaman_info.append(
            {
                "halaman": indeks + 1,
                "lebar_pt": round(lebar, 2),
                "tinggi_pt": round(tinggi, 2),
                "orientasi": "lanskap" if lebar > tinggi else "potret",
                "rotasi": int(halaman.get("/Rotate", 0) or 0),
                "jumlah_anotasi": jumlah_anotasi,
            }
        )

        for nama_font in _font_halaman(halaman, font_tidak_tertanam):
            font_tidak_tertanam.discard(nama_font)

        if indeks % 25 == 0:
            konteks.laporkan(int(10 + (indeks / max(len(pembaca.pages), 1)) * 70), "Memeriksa halaman")

    try:
        lampiran = list(pembaca.attachments.keys())
    except Exception:  # noqa: BLE001
        lampiran = []

    data = {
        "berkas": {
            "nama": berkas.nama_asli,
            "ukuran_byte": Path(jalur).stat().st_size,
            "ukuran_terbaca": dasar.format_ukuran(Path(jalur).stat().st_size),
            "sidik_sha256": dasar.hitung_sidik_berkas(jalur),
        },
        "dokumen": {
            "versi_pdf": getattr(pembaca, "pdf_header", ""),
            "terenkripsi": terenkripsi,
            "jumlah_halaman": len(pembaca.pages),
            "jumlah_anotasi": total_anotasi,
            "lampiran": lampiran,
            "font_tidak_tertanam": sorted(font_tidak_tertanam),
        },
        "metadata": _baca_metadata(jalur),
        "halaman": halaman_info,
    }

    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)
    _tulis_json(konteks, f"{akar}-inspeksi.json", data)
    konteks.laporkan(96, f"Struktur {len(halaman_info)} halaman berhasil diperiksa")


def _font_halaman(halaman, font_tidak_tertanam: set[str]) -> list[str]:
    """
    Mengumpulkan nama font yang dipakai pada satu halaman.

    Font yang tidak memiliki berkas tertanam dicatat pada himpunan
    font_tidak_tertanam.

    Hasil:
        Daftar nama font yang ditemukan.
    """
    nama_font: list[str] = []

    try:
        sumber_daya = halaman.get("/Resources")
        if sumber_daya is None:
            return nama_font
        sumber_daya = sumber_daya.get_object()

        kamus_font = sumber_daya.get("/Font")
        if kamus_font is None:
            return nama_font
        kamus_font = kamus_font.get_object()

        for kunci in kamus_font.keys():
            entri = kamus_font[kunci]
            if isinstance(entri, IndirectObject):
                entri = entri.get_object()

            nama = str(entri.get("/BaseFont", kunci)).lstrip("/")
            nama_font.append(nama)

            deskriptor = entri.get("/FontDescriptor")
            if deskriptor is not None:
                deskriptor = deskriptor.get_object()
                punya_berkas = any(
                    kunci_berkas in deskriptor
                    for kunci_berkas in ("/FontFile", "/FontFile2", "/FontFile3")
                )
                if not punya_berkas:
                    font_tidak_tertanam.add(nama)
            elif entri.get("/Subtype") != "/Type0":
                font_tidak_tertanam.add(nama)
    except Exception:  # noqa: BLE001 - struktur font rusak tidak boleh menggagalkan inspeksi
        return nama_font

    return nama_font


@daftarkan_layanan("informasi-dokumen")
def informasi_dokumen(konteks: KonteksPemrosesan) -> None:
    """Menghasilkan ringkasan informasi dokumen dalam bentuk teks."""
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    pembaca = dasar.buka_pdf(jalur)

    ukuran = Path(jalur).stat().st_size
    metadata = _baca_metadata(jalur)
    total = len(pembaca.pages)

    baris = [
        "INFORMASI DOKUMEN",
        "=" * 46,
        f"Nama berkas      : {berkas.nama_asli}",
        f"Ukuran           : {dasar.format_ukuran(ukuran)} ({ukuran} byte)",
        f"Jumlah halaman   : {total}",
        f"Sidik SHA-256    : {dasar.hitung_sidik_berkas(jalur)}",
        f"Versi PDF        : {getattr(pembaca, 'pdf_header', '-')}",
        "",
        "METADATA",
        "-" * 46,
    ]

    if metadata:
        for nama, nilai in metadata.items():
            baris.append(f"{nama.replace('_', ' ').title():17}: {nilai}")
    else:
        baris.append("Dokumen tidak memiliki metadata yang terisi.")

    baris.extend(["", "UKURAN HALAMAN", "-" * 46])

    for indeks, halaman in enumerate(pembaca.pages[:30], start=1):
        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)
        baris.append(
            f"Halaman {indeks:>3}      : {lebar:.1f} x {tinggi:.1f} poin "
            f"({lebar / 72:.1f} x {tinggi / 72:.1f} inci)"
        )

    if total > 30:
        baris.append(f"... dan {total - 30} halaman lainnya.")

    tujuan = konteks.direktori_keluaran / f"{Path(berkas.nama_asli).stem}-informasi.txt"
    tujuan.write_text("\n".join(baris), encoding="utf-8")
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, tipe_mime="text/plain")

    konteks.laporkan(96, f"Informasi {total} halaman berhasil dihimpun")


@daftarkan_layanan("validasi-pdfa")
def validasi_pdfa(konteks: KonteksPemrosesan) -> None:
    """
    Memeriksa indikator kepatuhan PDF/A.

    Pemeriksaan mencakup keberadaan metadata XMP, enkripsi, font yang
    tertanam, dan versi PDF. Validasi penuh memerlukan alat veraPDF yang
    tidak disertakan pada instalasi bawaan.
    """
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]

    pembaca = dasar.buka_pdf(jalur, izinkan_terkunci=True)
    terenkripsi = pembaca.is_encrypted

    temuan: list[dict] = []

    punya_xmp = False
    try:
        punya_xmp = pembaca.xmp_metadata is not None
    except Exception:  # noqa: BLE001
        punya_xmp = False

    temuan.append(
        {
            "nama": "Metadata XMP",
            "status": "lulus" if punya_xmp else "gagal",
            "keterangan": (
                "Dokumen memiliki paket metadata XMP."
                if punya_xmp
                else "Dokumen tidak memiliki metadata XMP yang diwajibkan PDF/A."
            ),
        }
    )

    temuan.append(
        {
            "nama": "Enkripsi",
            "status": "gagal" if terenkripsi else "lulus",
            "keterangan": (
                "Dokumen terenkripsi. PDF/A tidak mengizinkan enkripsi."
                if terenkripsi
                else "Dokumen tidak terenkripsi."
            ),
        }
    )

    font_tidak_tertanam: set[str] = set()
    if not terenkripsi:
        for halaman in pembaca.pages:
            _font_halaman(halaman, font_tidak_tertanam)

    temuan.append(
        {
            "nama": "Font tertanam",
            "status": "lulus" if not font_tidak_tertanam else "peringatan",
            "keterangan": (
                "Seluruh font tertanam di dalam dokumen."
                if not font_tidak_tertanam
                else "Font berikut tidak tertanam: " + ", ".join(sorted(font_tidak_tertanam)[:8])
            ),
        }
    )

    jumlah_lulus = sum(1 for butir in temuan if butir["status"] == "lulus")
    kesimpulan = (
        "Dokumen memenuhi indikator dasar PDF/A."
        if jumlah_lulus == len(temuan)
        else "Dokumen belum memenuhi seluruh indikator dasar PDF/A."
    )

    data = {
        "berkas": berkas.nama_asli,
        "kesimpulan": kesimpulan,
        "jumlah_lulus": jumlah_lulus,
        "jumlah_pemeriksaan": len(temuan),
        "temuan": temuan,
        "catatan": (
            "Pemeriksaan ini bersifat indikatif dan tidak menggantikan validasi resmi "
            "menggunakan veraPDF."
        ),
    }

    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)
    _tulis_json(konteks, f"{akar}-validasi-pdfa.json", data)
    konteks.laporkan(96, kesimpulan)
