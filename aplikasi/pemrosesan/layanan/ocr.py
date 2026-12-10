"""
Layanan pengenalan teks (OCR).

Mesin OCR memakai Tesseract. Modul ini mendeteksi keberadaan biner
Tesseract beserta data bahasanya, menjalankannya melalui subprocess
yang aman, dan menyusun hasilnya menjadi teks, JSON, Markdown, atau
lapisan teks tak terlihat pada dokumen.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from django.conf import settings

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.registri import daftarkan_layanan

# Resolusi render untuk OCR. Nilai ini memberi keseimbangan antara
# akurasi pengenalan dan waktu proses.
DPI_OCR = 300

# Batas waktu satu pemanggilan Tesseract dalam detik.
BATAS_WAKTU_TESSERACT = 120


def cari_tesseract() -> str | None:
    """
    Mencari lokasi biner Tesseract pada sistem.

    Hasil:
        Jalur biner Tesseract, atau None bila tidak ditemukan.
    """
    lokasi = (settings.LOKASI_TESSERACT or "").strip()

    if lokasi:
        jalur = Path(lokasi)
        if jalur.is_file():
            return str(jalur)
        if jalur.is_dir():
            for nama in ("tesseract.exe", "tesseract"):
                kandidat = jalur / nama
                if kandidat.is_file():
                    return str(kandidat)

    return shutil.which("tesseract")


def bahasa_tersedia() -> list[str]:
    """Mengembalikan daftar kode bahasa OCR yang terpasang."""
    biner = cari_tesseract()
    if not biner:
        return []

    try:
        hasil = subprocess.run(
            [biner, "--list-langs"],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return []

    baris = (hasil.stdout or "").splitlines()
    return [butir.strip() for butir in baris[1:] if butir.strip()]


def mesin_ocr_tersedia() -> bool:
    """Menandakan apakah mesin OCR siap dipakai."""
    return cari_tesseract() is not None


def _pastikan_mesin(bahasa: str) -> str:
    """
    Memastikan mesin OCR tersedia sebelum pemrosesan.

    Parameter:
        bahasa: Kode bahasa yang diminta, misalnya "ind+eng".

    Hasil:
        Jalur biner Tesseract.

    Galat:
        GalatPemrosesan bila mesin atau data bahasa tidak tersedia.
    """
    biner = cari_tesseract()

    if not biner:
        raise GalatPemrosesan(
            "Mesin OCR Tesseract belum terpasang pada server ini. "
            "Pasang Tesseract lalu atur variabel DOKUVIA_LOKASI_TESSERACT. "
            "Lihat dokumentasi PANDUAN_INSTALASI.md bagian dependensi opsional."
        )

    terpasang = set(bahasa_tersedia())
    diminta = {kode.strip() for kode in bahasa.split("+") if kode.strip()}
    hilang = diminta - terpasang

    if hilang and terpasang:
        raise GalatPemrosesan(
            "Data bahasa OCR berikut belum terpasang: "
            + ", ".join(sorted(hilang))
            + ". Bahasa yang tersedia: "
            + ", ".join(sorted(terpasang))
            + "."
        )

    return biner


def _jalankan_ocr(jalur_gambar: Path, bahasa: str, keluaran_tsv: bool = False) -> str:
    """
    Menjalankan Tesseract pada satu berkas gambar.

    Parameter:
        jalur_gambar: Lokasi gambar yang akan dikenali.
        bahasa: Kode bahasa OCR.
        keluaran_tsv: Meminta keluaran TSV berisi koordinat kata.

    Hasil:
        Keluaran teks Tesseract.
    """
    biner = _pastikan_mesin(bahasa)

    perintah = [biner, str(jalur_gambar), "stdout", "-l", bahasa, "--psm", "3"]
    if keluaran_tsv:
        perintah.append("tsv")

    try:
        hasil = subprocess.run(
            perintah,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=BATAS_WAKTU_TESSERACT,
            check=False,
            cwd=str(jalur_gambar.parent),
        )
    except subprocess.TimeoutExpired as galat:
        raise GalatPemrosesan(
            "Pengenalan teks melewati batas waktu. Coba proses lebih sedikit halaman."
        ) from galat
    except OSError as galat:
        raise GalatPemrosesan("Mesin OCR tidak dapat dijalankan pada server ini.") from galat

    if hasil.returncode != 0:
        raise GalatPemrosesan(
            "Pengenalan teks gagal. Periksa kembali berkas dan data bahasa OCR."
        )

    return hasil.stdout or ""


def _ocr_halaman(jalur, indeks: int, bahasa: str, tsv: bool = False):
    """
    Mengenali teks satu halaman dokumen.

    Hasil:
        Teks halaman, atau daftar kata beserta koordinat bila tsv benar.
    """
    gambar = dasar.render_halaman(jalur, indeks, dpi=DPI_OCR)
    lebar_pt = float(gambar.width) / (DPI_OCR / 72)
    tinggi_pt = float(gambar.height) / (DPI_OCR / 72)

    with tempfile.TemporaryDirectory(prefix="dokuvia-ocr-") as direktori:
        jalur_gambar = Path(direktori) / "halaman.png"
        jalur_gambar.write_bytes(dasar.gambar_ke_bytes(gambar, "png").getvalue())
        keluaran = _jalankan_ocr(jalur_gambar, bahasa, keluaran_tsv=tsv)

    if not tsv:
        return keluaran, lebar_pt, tinggi_pt

    return _urai_tsv(keluaran), lebar_pt, tinggi_pt


def _aman_latin1(teks: str) -> str:
    """
    Menyesuaikan teks agar dapat digambar oleh font standar PDF.

    Font standar Helvetica hanya mendukung karakter Latin-1. Karakter di luar
    jangkauan tersebut diganti dengan tanda tanya agar proses pembentukan
    lapisan teks tidak gagal.

    Parameter:
        teks: Teks hasil pengenalan.

    Hasil:
        Teks yang seluruh karakternya berada pada jangkauan Latin-1.
    """
    return teks.encode("latin-1", errors="replace").decode("latin-1")


def _urai_tsv(isi_tsv: str) -> list[dict]:
    """
    Mengurai keluaran TSV Tesseract menjadi daftar kata.

    Hasil:
        Daftar kamus berisi teks, koordinat piksel, dan tingkat keyakinan.
    """
    kata: list[dict] = []
    baris = (isi_tsv or "").splitlines()

    for baris_isi in baris[1:]:
        kolom = baris_isi.split("\t")
        if len(kolom) < 12:
            continue
        if kolom[0] != "5":
            continue

        teks = kolom[11].strip()
        if not teks:
            continue

        try:
            kata.append(
                {
                    "teks": teks,
                    "kiri": int(kolom[6]),
                    "atas": int(kolom[7]),
                    "lebar": int(kolom[8]),
                    "tinggi": int(kolom[9]),
                    "keyakinan": float(kolom[10]) if kolom[10] not in {"", "-1"} else 0.0,
                }
            )
        except ValueError:
            continue

    return kata


@daftarkan_layanan("ocr-pdf")
def ocr_pdf(konteks: KonteksPemrosesan) -> None:
    """
    Mengenali teks dokumen pindaian dan menyimpannya sebagai berkas.

    Parameter formulir:
        bahasa, halaman, format_keluaran.
    """
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)
    judul = dasar.judul_dari_nama_berkas(berkas.nama_asli)

    bahasa = konteks.ambil_pilihan("bahasa", "ind+eng")
    format_keluaran = konteks.ambil_pilihan("format_keluaran", "teks")

    total = dasar.jumlah_halaman(jalur)
    dipilih = dasar.parse_halaman(konteks.ambil_teks("halaman"), total)

    hasil_halaman: list[tuple[int, str, float]] = []

    for urutan, nomor in enumerate(dipilih):
        teks, _, _ = _ocr_halaman(jalur, nomor - 1, bahasa)
        teks = dasar.normalisasi_teks(teks)

        # Perkiraan keyakinan dari proporsi kata yang dikenali.
        kata = teks.split()
        keyakinan = min(100.0, len(kata) * 2.5) if kata else 0.0
        hasil_halaman.append((nomor, teks, keyakinan))

        konteks.laporkan(
            int(5 + ((urutan + 1) / len(dipilih)) * 85),
            f"Mengenali halaman {nomor} dari {len(dipilih)}",
        )

    if not any(teks for _, teks, _ in hasil_halaman):
        raise GalatPemrosesan(
            "Tidak ada teks yang berhasil dikenali. Pastikan dokumen berisi hasil pindaian "
            "yang jelas dan data bahasa OCR sudah terpasang."
        )

    if format_keluaran == "json":
        data = {
            "judul": judul,
            "bahasa": bahasa,
            "halaman": [
                {"nomor": nomor, "teks": teks, "jumlah_kata": len(teks.split())}
                for nomor, teks, _ in hasil_halaman
            ],
        }
        tujuan = konteks.direktori_keluaran / f"{akar}-ocr.json"
        tujuan.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        konteks.tambah_keluaran(tujuan, nama=tujuan.name, tipe_mime="application/json")
    elif format_keluaran == "markdown":
        bagian = [f"# {judul}", ""]
        for nomor, teks, _ in hasil_halaman:
            bagian.extend([f"## Halaman {nomor}", "", teks or "_Tidak ada teks._", ""])
        tujuan = konteks.direktori_keluaran / f"{akar}-ocr.md"
        tujuan.write_text("\n".join(bagian), encoding="utf-8")
        konteks.tambah_keluaran(tujuan, nama=tujuan.name, tipe_mime="text/markdown")
    else:
        isi = "\n\n".join(
            f"--- Halaman {nomor} ---\n\n{teks or '(tidak ada teks)'}"
            for nomor, teks, _ in hasil_halaman
        )
        tujuan = konteks.direktori_keluaran / f"{akar}-ocr.txt"
        tujuan.write_text(isi, encoding="utf-8")
        konteks.tambah_keluaran(tujuan, nama=tujuan.name, tipe_mime="text/plain")

    total_kata = sum(len(teks.split()) for _, teks, _ in hasil_halaman)
    konteks.laporkan(96, f"{total_kata} kata dikenali dari {len(dipilih)} halaman")


@daftarkan_layanan("pdf-tercari")
def pdf_tercari(konteks: KonteksPemrosesan) -> None:
    """
    Menambahkan lapisan teks tak terlihat pada dokumen pindaian.

    Parameter formulir:
        bahasa, halaman.
    """
    from pypdf import PdfWriter
    from reportlab.pdfbase.pdfmetrics import stringWidth

    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    bahasa = konteks.ambil_pilihan("bahasa", "ind+eng")
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)
    dipilih = set(dasar.parse_halaman(konteks.ambil_teks("halaman"), total))

    penulis = PdfWriter()
    halaman_berteks = 0

    for indeks, halaman in enumerate(pembaca.pages):
        lebar_pt = float(halaman.mediabox.width)
        tinggi_pt = float(halaman.mediabox.height)

        if (indeks + 1) not in dipilih:
            penulis.add_page(halaman)
            continue

        kata, lebar_gambar_pt, tinggi_gambar_pt = _ocr_halaman(jalur, indeks, bahasa, tsv=True)

        if not kata:
            penulis.add_page(halaman)
            continue

        skala_x = lebar_pt / lebar_gambar_pt if lebar_gambar_pt else 1
        skala_y = tinggi_pt / tinggi_gambar_pt if tinggi_gambar_pt else 1

        # Nilai dibekukan lewat argumen bawaan agar setiap halaman memakai
        # koordinat dan skala miliknya sendiri.
        def gambar(lapisan, _lebar, _tinggi, daftar_kata=kata, sx=skala_x, sy=skala_y, tinggi=tinggi_pt):
            for butir in daftar_kata:
                ukuran = max(4.0, (butir["tinggi"] * sy) * 0.92)
                x = butir["kiri"] * sx
                y = tinggi - ((butir["atas"] + butir["tinggi"]) * sy)

                # Huruf di luar Latin-1 tidak dapat digambar oleh font standar
                # Helvetica, jadi diganti agar lapisan tetap terbentuk.
                teks_kata = _aman_latin1(butir["teks"])
                if not teks_kata.strip():
                    continue

                lebar_teks = stringWidth(teks_kata, "Helvetica", ukuran)
                lebar_kotak = butir["lebar"] * sx
                if lebar_teks <= 0 or lebar_kotak <= 0:
                    continue

                lapisan.saveState()
                lapisan.translate(x, y)
                lapisan.scale(lebar_kotak / lebar_teks, 1)

                # Mode render 3 membuat teks tidak terlihat namun tetap dapat
                # dicari dan disalin. Mode ini hanya tersedia pada objek teks,
                # bukan pada kanvas.
                objek_teks = lapisan.beginText(0, 0)
                objek_teks.setTextRenderMode(3)
                objek_teks.setFont("Helvetica", ukuran)
                objek_teks.textOut(teks_kata)
                lapisan.drawText(objek_teks)

                lapisan.restoreState()

        penulis.add_page(dasar.tempel_ke_salinan(halaman, lebar_pt, tinggi_pt, gambar))
        halaman_berteks += 1

        konteks.laporkan(
            int(5 + ((indeks + 1) / total) * 85),
            f"Menambahkan lapisan teks halaman {indeks + 1}",
        )

    if halaman_berteks == 0:
        raise GalatPemrosesan(
            "Tidak ada halaman yang berhasil dikenali. Pastikan dokumen berisi pindaian yang jelas."
        )

    tujuan = konteks.direktori_keluaran / f"{akar}-dapat-dicari.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))

    konteks.laporkan(96, f"{halaman_berteks} halaman kini dapat dicari")


@daftarkan_layanan("pdf-ke-json-ocr")
def pdf_ke_json_ocr(konteks: KonteksPemrosesan) -> None:
    """Menghasilkan JSON terstruktur dari dokumen pindaian melalui OCR."""
    konteks.parameter["format_keluaran"] = "json"
    ocr_pdf(konteks)


@daftarkan_layanan("pdf-ke-markdown-ocr")
def pdf_ke_markdown_ocr(konteks: KonteksPemrosesan) -> None:
    """Menghasilkan Markdown dari dokumen pindaian melalui OCR."""
    konteks.parameter["format_keluaran"] = "markdown"
    ocr_pdf(konteks)
