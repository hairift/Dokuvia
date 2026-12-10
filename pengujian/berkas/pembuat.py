"""
Pembuat berkas contoh untuk pengujian otomatis.

Semua berkas dibuat langsung di memori atau di direktori sementara pengujian,
sehingga pengujian tidak bergantung pada berkas statis di dalam repositori.
Dokumen yang dihasilkan selalu berisi teks yang dapat diperiksa kembali,
sehingga pengujian dapat memastikan isi dokumen benar, bukan sekadar
memeriksa kode status HTTP.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

# Teks penanda yang ditanam pada setiap dokumen uji. Pengujian memakai teks
# ini untuk memastikan hasil pemrosesan benar-benar berisi isi dokumen.
TEKS_PENANDA = "RAHASIA-DOKUVIA-UJI"
TEKS_JUDUL = "Laporan Keuangan Tahunan"


def buat_pdf(
    jumlah_halaman: int = 2,
    judul: str = TEKS_JUDUL,
    teks_tambahan: str = TEKS_PENANDA,
    dengan_gambar: bool = False,
    ukuran: tuple[float, float] = (595.28, 841.89),
) -> bytes:
    """
    Membuat dokumen PDF berisi teks yang dapat diekstrak kembali.

    Parameter:
        jumlah_halaman: Banyaknya halaman yang dibuat.
        judul: Judul yang ditulis pada setiap halaman.
        teks_tambahan: Baris teks kedua pada setiap halaman.
        dengan_gambar: Menambahkan gambar vektor pada halaman pertama.
        ukuran: Ukuran halaman dalam poin.

    Hasil:
        Isi berkas PDF dalam bentuk byte.
    """
    penampung = io.BytesIO()
    dokumen = canvas.Canvas(penampung, pagesize=ukuran)
    lebar, tinggi = ukuran

    for nomor in range(jumlah_halaman):
        dokumen.setFont("Helvetica-Bold", 22)
        dokumen.drawString(72, tinggi - 100, f"{judul} {nomor + 1}")

        dokumen.setFont("Helvetica", 11)
        dokumen.drawString(72, tinggi - 130, teks_tambahan)
        dokumen.drawString(72, tinggi - 150, "Baris ketiga dengan kolom lebar")
        dokumen.drawString(72, tinggi - 170, "Nilai 1.234.567 rupiah")

        if dengan_gambar and nomor == 0:
            gambar = _gambar_bytes()
            dokumen.drawImage(
                ImageReader(io.BytesIO(gambar)),
                72,
                tinggi - 420,
                width=300,
                height=200,
            )

        dokumen.showPage()

    dokumen.save()
    return penampung.getvalue()


def _gambar_bytes(ukuran: tuple[int, int] = (600, 400), warna: tuple[int, int, int] = (220, 60, 90)) -> bytes:
    """Membuat gambar PNG sederhana di memori."""
    penampung = io.BytesIO()
    Image.new("RGB", ukuran, warna).save(penampung, format="PNG")
    return penampung.getvalue()


def buat_png(ukuran: tuple[int, int] = (600, 400), warna: tuple[int, int, int] = (59, 130, 246)) -> bytes:
    """Membuat berkas PNG sederhana di memori."""
    return _gambar_bytes(ukuran, warna)


def buat_jpg(ukuran: tuple[int, int] = (600, 400)) -> bytes:
    """Membuat berkas JPEG sederhana di memori."""
    penampung = io.BytesIO()
    Image.new("RGB", ukuran, (30, 120, 200)).save(penampung, format="JPEG")
    return penampung.getvalue()


def buat_txt(isi: str = f"{TEKS_JUDUL}\n{TEKS_PENANDA}\nBaris ketiga.\n") -> bytes:
    """Membuat berkas teks biasa."""
    return isi.encode("utf-8")


def buat_html(isi: str = "") -> bytes:
    """Membuat berkas HTML sederhana yang dapat dikonversi menjadi PDF."""
    badan = isi or (
        f"<h1>{TEKS_JUDUL}</h1>"
        f"<p>{TEKS_PENANDA}</p>"
        "<p>Paragraf kedua berisi keterangan tambahan.</p>"
        "<ul><li>Butir pertama</li><li>Butir kedua</li></ul>"
    )
    return f"<!DOCTYPE html><html><body>{badan}</body></html>".encode("utf-8")


def buat_docx() -> bytes:
    """Membuat berkas DOCX minimal yang sah beserta isi teksnya."""
    from docx import Document

    dokumen = Document()
    dokumen.add_heading(TEKS_JUDUL, level=1)
    dokumen.add_paragraph(TEKS_PENANDA)
    dokumen.add_paragraph("Paragraf kedua pada dokumen Word.")

    penampung = io.BytesIO()
    dokumen.save(penampung)
    return penampung.getvalue()


def buat_xlsx() -> bytes:
    """Membuat berkas XLSX minimal yang sah beserta isi selnya."""
    from openpyxl import Workbook

    buku = Workbook()
    lembar = buku.active
    lembar.title = "Ringkasan"
    lembar["A1"] = "Keterangan"
    lembar["B1"] = "Nilai"
    lembar["A2"] = TEKS_PENANDA
    lembar["B2"] = 1234567

    penampung = io.BytesIO()
    buku.save(penampung)
    return penampung.getvalue()


def buat_pptx() -> bytes:
    """Membuat berkas PPTX minimal yang sah beserta isi teksnya."""
    from pptx import Presentation
    from pptx.util import Inches

    presentasi = Presentation()
    slide = presentasi.slides.add_slide(presentasi.slide_layouts[1])
    slide.shapes.title.text = TEKS_JUDUL
    slide.placeholders[1].text = TEKS_PENANDA

    penampung = io.BytesIO()
    presentasi.save(penampung)
    return penampung.getvalue()


def buat_odt() -> bytes:
    """
    Membuat berkas ODT minimal yang sah beserta isi teksnya.

    Berkas OpenDocument adalah arsip ZIP dengan struktur tertentu. Berkas ini
    disusun langsung tanpa pustaka tambahan agar tidak menambah dependensi
    pengujian. LibreOffice dapat membukanya karena strukturnya lengkap.

    Hasil:
        Isi berkas ODT dalam bentuk byte.
    """
    mimetype = "application/vnd.oasis.opendocument.text"

    manifes = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0"'
        ' manifest:version="1.2">'
        '<manifest:file-entry manifest:full-path="/" manifest:media-type="'
        + mimetype
        + '"/>'
        '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
        "</manifest:manifest>"
    )

    isi = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content'
        ' xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"'
        ' xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"'
        ' office:version="1.2">'
        "<office:body><office:text>"
        f"<text:h text:outline-level=\"1\">{TEKS_JUDUL}</text:h>"
        f"<text:p>{TEKS_PENANDA}</text:p>"
        "<text:p>Paragraf kedua pada dokumen OpenDocument.</text:p>"
        "</office:text></office:body>"
        "</office:document-content>"
    )

    penampung = io.BytesIO()
    with zipfile.ZipFile(penampung, "w") as arsip:
        # Berkas mimetype harus disimpan tanpa kompresi pada entri pertama.
        arsip.writestr(
            zipfile.ZipInfo("mimetype"),
            mimetype,
            compress_type=zipfile.ZIP_STORED,
        )
        arsip.writestr("META-INF/manifest.xml", manifes, compress_type=zipfile.ZIP_DEFLATED)
        arsip.writestr("content.xml", isi, compress_type=zipfile.ZIP_DEFLATED)

    return penampung.getvalue()


def buat_pdf_pindaian(
    jumlah_halaman: int = 1,
    judul: str = TEKS_JUDUL,
    teks_tambahan: str = TEKS_PENANDA,
) -> bytes:
    """
    Membuat PDF yang menyerupai hasil pindaian.

    Halaman dibentuk dari gambar berisi teks, tanpa lapisan teks sama sekali.
    Dokumen seperti ini dipakai untuk menguji alat OCR, karena teks hanya
    dapat diperoleh kembali melalui pengenalan karakter.

    Parameter:
        jumlah_halaman: Banyaknya halaman yang dibuat.
        judul: Judul yang ditulis pada gambar.
        teks_tambahan: Baris kedua pada gambar.

    Hasil:
        Isi berkas PDF dalam bentuk byte.
    """
    from PIL import ImageDraw, ImageFont

    ukuran = (1240, 1754)  # Sekitar A4 pada 150 DPI
    halaman_gambar: list[bytes] = []

    for nomor in range(jumlah_halaman):
        kanvas = Image.new("RGB", ukuran, (255, 255, 255))
        pelukis = ImageDraw.Draw(kanvas)

        try:
            font_judul = ImageFont.truetype("arial.ttf", 44)
            font_isi = ImageFont.truetype("arial.ttf", 28)
        except OSError:
            font_judul = ImageFont.load_default()
            font_isi = ImageFont.load_default()

        pelukis.text((110, 140), f"{judul} {nomor + 1}", fill=(0, 0, 0), font=font_judul)
        pelukis.text((110, 240), teks_tambahan, fill=(0, 0, 0), font=font_isi)
        pelukis.text((110, 300), "Baris kedua dokumen pindaian", fill=(0, 0, 0), font=font_isi)

        penampung = io.BytesIO()
        kanvas.save(penampung, format="PNG")
        halaman_gambar.append(penampung.getvalue())

    keluaran = io.BytesIO()
    dokumen = canvas.Canvas(keluaran, pagesize=(595.28, 841.89))
    for data in halaman_gambar:
        dokumen.drawImage(
            ImageReader(io.BytesIO(data)), 0, 0, width=595.28, height=841.89
        )
        dokumen.showPage()
    dokumen.save()

    return keluaran.getvalue()


def buat_pdf_tabel(jumlah_baris: int = 4) -> bytes:
    """
    Membuat PDF berisi tabel sederhana dengan kolom sejajar.

    Setiap sel ditulis pada posisi horizontal tetap sehingga ekstraksi teks
    menghasilkan jarak lebar antar kolom. Tata letak ini dipakai untuk menguji
    alat pengenalan tabel.

    Parameter:
        jumlah_baris: Banyaknya baris data selain baris judul.

    Hasil:
        Isi berkas PDF dalam bentuk byte.
    """
    penampung = io.BytesIO()
    dokumen = canvas.Canvas(penampung, pagesize=(595.28, 841.89))

    kolom_x = (72, 260, 380, 500)
    judul_kolom = ("Nama Barang", "Jumlah", "Harga", "Total")
    y = 760

    dokumen.setFont("Helvetica-Bold", 12)
    for posisi, teks in zip(kolom_x, judul_kolom):
        dokumen.drawString(posisi, y, teks)

    dokumen.setFont("Helvetica", 11)
    for nomor in range(1, jumlah_baris + 1):
        y -= 26
        nilai = ("Kertas A4", str(nomor), "50000", str(nomor * 50000))
        for posisi, teks in zip(kolom_x, nilai):
            dokumen.drawString(posisi, y, teks)

    dokumen.showPage()
    dokumen.save()
    return penampung.getvalue()


def buat_zip(isi: dict[str, bytes] | None = None) -> bytes:
    """Membuat berkas ZIP berisi beberapa berkas teks."""
    penampung = io.BytesIO()
    with zipfile.ZipFile(penampung, "w", zipfile.ZIP_DEFLATED) as arsip:
        for nama, data in (isi or {"baca-saya.txt": b"Isi contoh\n"}).items():
            arsip.writestr(nama, data)
    return penampung.getvalue()


SANDI_SERTIFIKAT_UJI = "uji12345"


def buat_sertifikat_p12(
    nama: str = "Dokuvia Uji",
    sandi: str = SANDI_SERTIFIKAT_UJI,
) -> bytes:
    """
    Membuat sertifikat PKCS#12 yang ditandatangani sendiri untuk pengujian.

    Sertifikat ini hanya dipakai oleh pengujian otomatis dan tidak memiliki
    nilai kepercayaan di luar lingkungan pengujian.

    Parameter:
        nama: Nama umum (Common Name) pada sertifikat.
        sandi: Sandi pembuka berkas PKCS#12.

    Hasil:
        Isi berkas .p12 dalam bentuk byte.
    """
    import datetime

    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives.serialization import BestAvailableEncryption
    from cryptography.hazmat.primitives.serialization.pkcs12 import (
        serialize_key_and_certificates,
    )
    from cryptography.x509.oid import NameOID

    kunci = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subjek = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, nama)])
    sekarang = datetime.datetime.now(datetime.timezone.utc)

    sertifikat = (
        x509.CertificateBuilder()
        .subject_name(subjek)
        .issuer_name(subjek)
        .public_key(kunci.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(sekarang - datetime.timedelta(days=1))
        .not_valid_after(sekarang + datetime.timedelta(days=365))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(kunci, hashes.SHA256())
    )

    return serialize_key_and_certificates(
        nama.encode("utf-8"),
        kunci,
        sertifikat,
        None,
        BestAvailableEncryption(sandi.encode("utf-8")),
    )


def unggah(nama: str, isi: bytes) -> SimpleUploadedFile:
    """
    Membungkus isi byte menjadi berkas unggahan untuk klien pengujian.

    Parameter:
        nama: Nama berkas beserta ekstensinya.
        isi: Isi berkas dalam bentuk byte.

    Hasil:
        Berkas unggahan yang siap dikirim melalui formulir.
    """
    return SimpleUploadedFile(nama, isi)


def simpan_sementara(direktori: Path, nama: str, isi: bytes) -> Path:
    """
    Menulis isi byte ke berkas nyata di dalam direktori pengujian.

    Parameter:
        direktori: Direktori tujuan.
        nama: Nama berkas.
        isi: Isi berkas dalam bentuk byte.

    Hasil:
        Jalur berkas yang sudah ditulis.
    """
    direktori.mkdir(parents=True, exist_ok=True)
    jalur = direktori / nama
    jalur.write_bytes(isi)
    return jalur
