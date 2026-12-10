"""
Layanan konversi menuju PDF.

Mencakup konversi dokumen kantor melalui LibreOffice, konversi HTML dan
teks melalui mesin tata letak ReportLab, serta penyusunan gambar menjadi
PDF dengan berbagai tata letak.
"""

from __future__ import annotations

import html as modul_html
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

from django.conf import settings
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image as GambarPlatypus,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.registri import daftarkan_layanan

# Batas waktu konversi LibreOffice dalam detik.
BATAS_WAKTU_LIBREOFFICE = 180


def cari_libreoffice() -> str | None:
    """
    Mencari biner LibreOffice pada sistem.

    Hasil:
        Jalur biner soffice, atau None bila tidak ditemukan.
    """
    lokasi = (settings.LOKASI_LIBREOFFICE or "").strip()

    if lokasi:
        jalur = Path(lokasi)
        if jalur.is_file():
            return str(jalur)
        if jalur.is_dir():
            for nama in ("soffice.exe", "soffice", "libreoffice"):
                kandidat = jalur / nama
                if kandidat.is_file():
                    return str(kandidat)

    for nama in ("soffice", "libreoffice"):
        ditemukan = shutil.which(nama)
        if ditemukan:
            return ditemukan

    # Lokasi pemasangan umum pada Windows.
    for kandidat in (
        Path("C:/Program Files/LibreOffice/program/soffice.exe"),
        Path("C:/Program Files (x86)/LibreOffice/program/soffice.exe"),
    ):
        if kandidat.is_file():
            return str(kandidat)

    return None


def mesin_konversi_tersedia() -> bool:
    """Menandakan apakah LibreOffice tersedia untuk konversi dokumen kantor."""
    return cari_libreoffice() is not None


# ---------------------------------------------------------------------------
# Pengurai HTML sederhana
# ---------------------------------------------------------------------------

TAG_BLOK = {"p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "li", "pre", "blockquote", "td", "th"}


class PenguraiHtml(HTMLParser):
    """
    Mengubah HTML menjadi daftar blok teks sederhana.

    Pengurai ini sengaja dibatasi pada elemen teks yang umum. Elemen
    skrip dan gaya diabaikan agar isi berbahaya tidak ikut tercetak.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blok: list[tuple[str, str]] = []
        self._tag_aktif: str = "p"
        self._penampung: list[str] = []
        self._abaikan: int = 0
        self._dalam_sel: bool = False

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in {"script", "style", "head", "nav", "footer", "svg"}:
            self._abaikan += 1
            return

        if tag in TAG_BLOK:
            self._selesaikan()
            self._tag_aktif = tag
        elif tag == "br":
            self._penampung.append("\n")
        elif tag == "img":
            for kunci, nilai in attrs:
                if kunci == "alt" and nilai:
                    self._penampung.append(f"[{nilai}]")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "head", "nav", "footer", "svg"}:
            self._abaikan = max(0, self._abaikan - 1)
            return

        if tag in TAG_BLOK:
            self._selesaikan()

    def handle_data(self, data: str) -> None:
        if self._abaikan:
            return
        self._penampung.append(data)

    def _selesaikan(self) -> None:
        """Menutup blok yang sedang dikumpulkan."""
        teks = " ".join("".join(self._penampung).split())
        if teks:
            self.blok.append((self._tag_aktif, teks))
        self._penampung = []

    def tutup(self) -> list[tuple[str, str]]:
        """Menyelesaikan penguraian dan mengembalikan daftar blok."""
        self._selesaikan()
        return self.blok


def _gaya_dokumen(ukuran_kertas: tuple[float, float], margin: float) -> dict:
    """Menyiapkan gaya paragraf untuk dokumen hasil konversi."""
    dasar_gaya = getSampleStyleSheet()
    lebar_isi = ukuran_kertas[0] - (margin * 2)

    gaya = {
        "judul": ParagraphStyle(
            "JudulDokuvia",
            parent=dasar_gaya["Title"],
            fontName="Helvetica-Bold",
            fontSize=20,
            leading=26,
            spaceAfter=14,
            alignment=TA_LEFT,
            textColor="#0F172A",
        ),
        "h1": ParagraphStyle(
            "H1Dokuvia",
            parent=dasar_gaya["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=22,
            spaceBefore=16,
            spaceAfter=8,
            textColor="#0F172A",
        ),
        "h2": ParagraphStyle(
            "H2Dokuvia",
            parent=dasar_gaya["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=18,
            spaceBefore=12,
            spaceAfter=6,
            textColor="#1E293B",
        ),
        "h3": ParagraphStyle(
            "H3Dokuvia",
            parent=dasar_gaya["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=11.5,
            leading=16,
            spaceBefore=10,
            spaceAfter=4,
            textColor="#334155",
        ),
        "isi": ParagraphStyle(
            "IsiDokuvia",
            parent=dasar_gaya["BodyText"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=16,
            spaceAfter=8,
            alignment=TA_JUSTIFY,
            textColor="#1E293B",
        ),
        "kutipan": ParagraphStyle(
            "KutipanDokuvia",
            parent=dasar_gaya["BodyText"],
            fontName="Helvetica-Oblique",
            fontSize=10,
            leading=15,
            leftIndent=16,
            textColor="#475569",
            borderPadding=8,
            backColor="#F8FAFC",
        ),
        "kode": ParagraphStyle(
            "KodeDokuvia",
            parent=dasar_gaya["Code"],
            fontName="Courier",
            fontSize=8.5,
            leading=12,
            textColor="#0F172A",
            backColor="#F1F5F9",
            borderPadding=6,
        ),
        "tengah": ParagraphStyle(
            "TengahDokuvia",
            parent=dasar_gaya["BodyText"],
            fontName="Helvetica",
            fontSize=10,
            alignment=TA_CENTER,
            textColor="#64748B",
        ),
        "lebar_isi": lebar_isi,
    }

    return gaya


def _platipus_dari_blok(blok: list[tuple[str, str]], gaya: dict) -> list:
    """Mengubah daftar blok teks menjadi elemen tata letak ReportLab."""
    elemen: list = []
    daftar_aktif: list[str] = []

    def tutup_daftar() -> None:
        if daftar_aktif:
            elemen.append(
                ListFlowable(
                    [ListItem(Paragraph(butir, gaya["isi"]), leftIndent=12) for butir in daftar_aktif],
                    bulletType="bullet",
                    start="•",
                    leftIndent=18,
                )
            )
            daftar_aktif.clear()

    for tag, teks in blok:
        if tag == "li":
            daftar_aktif.append(modul_html.escape(teks))
            continue

        tutup_daftar()

        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            kunci = tag if tag in {"h1", "h2", "h3"} else "h3"
            elemen.append(Paragraph(modul_html.escape(teks), gaya[kunci]))
        elif tag == "pre":
            elemen.append(Paragraph(modul_html.escape(teks).replace(" ", "&nbsp;"), gaya["kode"]))
        elif tag == "blockquote":
            elemen.append(Paragraph(modul_html.escape(teks), gaya["kutipan"]))
        elif tag == "td" or tag == "th":
            elemen.append(Paragraph(modul_html.escape(teks), gaya["isi"]))
        else:
            elemen.append(Paragraph(modul_html.escape(teks), gaya["isi"]))

    tutup_daftar()
    return elemen


def html_ke_pdf(
    jalur_html: Path,
    jalur_pdf: Path,
    ukuran: str = "a4",
    orientasi: str = "potret",
    margin: float = 40,
    judul: str = "",
) -> Path:
    """
    Mengubah berkas HTML menjadi PDF.

    Parameter:
        jalur_html: Lokasi berkas HTML.
        jalur_pdf: Lokasi berkas PDF hasil.
        ukuran: Ukuran kertas.
        orientasi: Orientasi halaman.
        margin: Margin halaman dalam poin.
        judul: Judul dokumen pada metadata.

    Hasil:
        Jalur berkas PDF hasil.
    """
    jalur_html = Path(jalur_html)
    if not jalur_html.is_file():
        raise GalatPemrosesan("Berkas HTML tidak ditemukan.")

    isi = jalur_html.read_text(encoding="utf-8", errors="replace")

    pengurai = PenguraiHtml()
    try:
        pengurai.feed(isi)
    except Exception as galat:  # noqa: BLE001
        raise GalatPemrosesan("Isi HTML tidak dapat dibaca.") from galat

    blok = pengurai.tutup()

    if not blok:
        raise GalatPemrosesan("Berkas HTML tidak memiliki teks yang dapat dicetak.")

    lebar, tinggi = dasar.ukuran_kertas(ukuran, orientasi)
    gaya = _gaya_dokumen((lebar, tinggi), margin)
    elemen = _platipus_dari_blok(blok, gaya)

    dokumen = SimpleDocTemplate(
        str(jalur_pdf),
        pagesize=(lebar, tinggi),
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
        title=judul or jalur_html.stem,
        author="Dokuvia",
        creator="Dokuvia",
    )

    try:
        dokumen.build(elemen)
    except Exception as galat:  # noqa: BLE001
        raise GalatPemrosesan("HTML gagal diubah menjadi PDF.") from galat

    return Path(jalur_pdf)


def teks_ke_pdf(
    jalur_teks: Path,
    jalur_pdf: Path,
    ukuran: str = "a4",
    orientasi: str = "potret",
    margin: float = 40,
    judul: str = "",
) -> Path:
    """
    Mengubah berkas teks biasa menjadi PDF.

    Parameter:
        jalur_teks: Lokasi berkas teks.
        jalur_pdf: Lokasi berkas PDF hasil.
        ukuran, orientasi, margin: Pengaturan halaman.
        judul: Judul dokumen.

    Hasil:
        Jalur berkas PDF hasil.
    """
    jalur_teks = Path(jalur_teks)

    try:
        isi = jalur_teks.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        isi = jalur_teks.read_text(encoding="latin-1", errors="replace")

    if not isi.strip():
        raise GalatPemrosesan("Berkas teks kosong sehingga tidak dapat diubah menjadi PDF.")

    lebar, tinggi = dasar.ukuran_kertas(ukuran, orientasi)
    gaya = _gaya_dokumen((lebar, tinggi), margin)

    elemen: list = []
    if judul:
        elemen.append(Paragraph(modul_html.escape(judul), gaya["judul"]))
        elemen.append(Spacer(1, 6))

    for paragraf in re.split(r"\n\s*\n", isi):
        paragraf = paragraf.strip()
        if not paragraf:
            continue
        aman = modul_html.escape(paragraf).replace("\n", "<br/>")
        elemen.append(Paragraph(aman, gaya["isi"]))

    dokumen = SimpleDocTemplate(
        str(jalur_pdf),
        pagesize=(lebar, tinggi),
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
        title=judul or jalur_teks.stem,
        author="Dokuvia",
        creator="Dokuvia",
    )
    dokumen.build(elemen)

    return Path(jalur_pdf)


# ---------------------------------------------------------------------------
# Layanan konversi dokumen kantor
# ---------------------------------------------------------------------------


def _konversi_libreoffice(jalur_masukan: Path, direktori_keluaran: Path) -> Path:
    """
    Mengonversi dokumen kantor menjadi PDF melalui LibreOffice headless.

    Parameter:
        jalur_masukan: Berkas dokumen kantor.
        direktori_keluaran: Direktori tempat hasil disimpan.

    Hasil:
        Jalur berkas PDF hasil.

    Galat:
        GalatPemrosesan bila LibreOffice tidak tersedia atau konversi gagal.
    """
    biner = cari_libreoffice()

    if not biner:
        raise GalatPemrosesan(
            "LibreOffice belum terpasang pada server ini, sehingga konversi dokumen kantor "
            "belum dapat dijalankan. Pasang LibreOffice lalu atur variabel "
            "DOKUVIA_LOKASI_LIBREOFFICE. Lihat dokumentasi PANDUAN_INSTALASI.md."
        )

    direktori_keluaran.mkdir(parents=True, exist_ok=True)

    perintah = [
        biner,
        "--headless",
        "--norestore",
        "--convert-to",
        "pdf",
        "--outdir",
        str(direktori_keluaran),
        str(jalur_masukan),
    ]

    profil_sementara = direktori_keluaran / "profil-lo"
    perintah.insert(1, f"-env:UserInstallation=file:///{profil_sementara.as_posix()}")

    try:
        hasil = subprocess.run(
            perintah,
            capture_output=True,
            text=True,
            timeout=BATAS_WAKTU_LIBREOFFICE,
            check=False,
        )
    except subprocess.TimeoutExpired as galat:
        raise GalatPemrosesan(
            "Konversi melewati batas waktu. Dokumen mungkin terlalu besar atau rumit."
        ) from galat
    except OSError as galat:
        raise GalatPemrosesan("LibreOffice tidak dapat dijalankan pada server ini.") from galat

    if hasil.returncode != 0:
        raise GalatPemrosesan(
            "LibreOffice gagal mengonversi dokumen. Pastikan berkas tidak rusak atau terkunci sandi."
        )

    kandidat = sorted(direktori_keluaran.glob("*.pdf"))
    if not kandidat:
        raise GalatPemrosesan(
            "Konversi tidak menghasilkan berkas PDF. Format dokumen mungkin tidak didukung."
        )

    return kandidat[0]


def _konversi_umum(konteks: KonteksPemrosesan, akhiran: str) -> None:
    """
    Alur konversi bersama untuk dokumen kantor.

    Parameter:
        konteks: Konteks pemrosesan.
        akhiran: Akhiran nama berkas hasil.
    """
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    konteks.laporkan(20, "Menjalankan mesin konversi")
    direktori_sementara = konteks.direktori_sementara("libreoffice")

    hasil = _konversi_libreoffice(jalur, direktori_sementara)

    konteks.laporkan(85, "Memindahkan berkas hasil")
    tujuan = konteks.direktori_keluaran / f"{akar}-{akhiran}.pdf"
    shutil.move(str(hasil), str(tujuan))

    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))


@daftarkan_layanan("word-ke-pdf")
def word_ke_pdf(konteks: KonteksPemrosesan) -> None:
    """Mengubah dokumen Word menjadi PDF."""
    _konversi_umum(konteks, "dari-word")


@daftarkan_layanan("excel-ke-pdf")
def excel_ke_pdf(konteks: KonteksPemrosesan) -> None:
    """Mengubah lembar kerja Excel menjadi PDF."""
    _konversi_umum(konteks, "dari-excel")


@daftarkan_layanan("powerpoint-ke-pdf")
def powerpoint_ke_pdf(konteks: KonteksPemrosesan) -> None:
    """Mengubah presentasi menjadi PDF."""
    _konversi_umum(konteks, "dari-powerpoint")


@daftarkan_layanan("odf-ke-pdf")
def odf_ke_pdf(konteks: KonteksPemrosesan) -> None:
    """Mengubah dokumen OpenDocument menjadi PDF."""
    _konversi_umum(konteks, "dari-opendocument")


@daftarkan_layanan("html-ke-pdf")
def html_ke_pdf_layanan(konteks: KonteksPemrosesan) -> None:
    """
    Mengubah berkas HTML menjadi PDF.

    Parameter formulir:
        ukuran, orientasi, margin.
    """
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    ukuran = konteks.ambil_pilihan("ukuran", "a4")
    orientasi = konteks.ambil_pilihan("orientasi", "potret")
    margin = max(0.0, konteks.ambil_angka("margin", 40))

    tujuan = konteks.direktori_keluaran / f"{akar}.pdf"
    konteks.laporkan(40, "Menyusun tata letak HTML")
    html_ke_pdf(jalur, tujuan, ukuran, orientasi, margin, judul=dasar.judul_dari_nama_berkas(berkas.nama_asli))

    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))
    konteks.laporkan(96, "HTML berhasil diubah menjadi PDF")


@daftarkan_layanan("txt-ke-pdf")
def txt_ke_pdf(konteks: KonteksPemrosesan) -> None:
    """
    Mengubah berkas teks atau Markdown menjadi PDF.

    Parameter formulir:
        ukuran, orientasi, margin.
    """
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, ekstensi = dasar.pecah_nama_berkas(berkas.nama_asli)

    ukuran = konteks.ambil_pilihan("ukuran", "a4")
    orientasi = konteks.ambil_pilihan("orientasi", "potret")
    margin = max(0.0, konteks.ambil_angka("margin", 40))
    judul = dasar.judul_dari_nama_berkas(berkas.nama_asli)

    tujuan = konteks.direktori_keluaran / f"{akar}.pdf"

    if ekstensi.lower() in {".md", ".markdown"}:
        import markdown

        isi_markdown = Path(jalur).read_text(encoding="utf-8", errors="replace")
        isi_html = markdown.markdown(isi_markdown, extensions=["extra", "sane_lists"])

        berkas_html = konteks.direktori_sementara() / "sementara.html"
        berkas_html.write_text(
            f"<!DOCTYPE html><html><body>{isi_html}</body></html>", encoding="utf-8"
        )
        html_ke_pdf(berkas_html, tujuan, ukuran, orientasi, margin, judul=judul)
    else:
        teks_ke_pdf(jalur, tujuan, ukuran, orientasi, margin, judul=judul)

    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))
    konteks.laporkan(96, "Berkas teks berhasil diubah menjadi PDF")


# ---------------------------------------------------------------------------
# Layanan konversi gambar
# ---------------------------------------------------------------------------


def _konversi_gambar(konteks: KonteksPemrosesan, akhiran: str) -> None:
    """Alur konversi bersama untuk gambar menjadi PDF."""
    daftar_jalur = konteks.jalur_masukan
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    ukuran = konteks.ambil_pilihan("ukuran", "a4")
    orientasi = konteks.ambil_pilihan("orientasi", "potret")
    margin = max(0.0, konteks.ambil_angka("margin", 36))
    tata_letak = konteks.ambil_pilihan("tata_letak", "satu_per_halaman")

    if tata_letak == "sesuai_gambar":
        ukuran = "sesuai_gambar"

    konteks.laporkan(30, "Menyiapkan gambar")

    tujuan = konteks.direktori_keluaran / f"{akar}-{akhiran}.pdf"
    dasar.gabung_gambar_ke_pdf(
        daftar_jalur,
        tujuan,
        ukuran=ukuran,
        orientasi=orientasi,
        margin=margin,
    )

    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))
    konteks.laporkan(96, f"{len(daftar_jalur)} gambar berhasil disusun menjadi PDF")


@daftarkan_layanan("jpg-ke-pdf")
def jpg_ke_pdf(konteks: KonteksPemrosesan) -> None:
    """Mengubah gambar JPG menjadi PDF."""
    _konversi_gambar(konteks, "dari-jpg")


@daftarkan_layanan("png-ke-pdf")
def png_ke_pdf(konteks: KonteksPemrosesan) -> None:
    """Mengubah gambar PNG menjadi PDF."""
    _konversi_gambar(konteks, "dari-png")


@daftarkan_layanan("gambar-ke-pdf")
def gambar_ke_pdf(konteks: KonteksPemrosesan) -> None:
    """
    Menggabungkan banyak gambar menjadi satu PDF.

    Parameter formulir:
        tata_letak, ukuran, orientasi, margin.
    """
    _konversi_gambar(konteks, "dari-gambar")


@daftarkan_layanan("pindai-ke-pdf")
def pindai_ke_pdf(konteks: KonteksPemrosesan) -> None:
    """
    Menyusun hasil pindaian menjadi PDF dengan peningkatan kontras.

    Parameter formulir:
        ukuran, tingkatkan, hitam_putih.
    """
    from PIL import ImageEnhance, ImageOps

    daftar_jalur = konteks.jalur_masukan
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    ukuran = konteks.ambil_pilihan("ukuran", "a4")
    tingkatkan = konteks.ambil_boolean("tingkatkan", True)
    hitam_putih = konteks.ambil_boolean("hitam_putih", False)

    direktori_sementara = konteks.direktori_sementara("pindaian")
    jalur_olah: list[Path] = []

    for urutan, jalur in enumerate(daftar_jalur, start=1):
        citra = dasar.buka_gambar(jalur)

        if hitam_putih:
            citra = ImageOps.grayscale(citra).convert("RGB")
        if tingkatkan:
            citra = ImageEnhance.Contrast(citra).enhance(1.25)
            citra = ImageEnhance.Sharpness(citra).enhance(1.2)

        tujuan_gambar = direktori_sementara / f"pindaian-{urutan:03d}.jpg"
        tujuan_gambar.write_bytes(dasar.gambar_ke_bytes(citra, "jpg", kualitas=90).getvalue())
        jalur_olah.append(tujuan_gambar)

        konteks.laporkan(int(10 + (urutan / len(daftar_jalur)) * 70), "Meningkatkan hasil pindaian")

    tujuan = konteks.direktori_keluaran / f"{akar}-pindaian.pdf"
    dasar.gabung_gambar_ke_pdf(
        jalur_olah,
        tujuan,
        ukuran=ukuran if ukuran != "sesuai_gambar" else "a4",
        orientasi="potret",
        margin=0,
    )

    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))
    konteks.laporkan(96, f"{len(daftar_jalur)} halaman pindaian disusun")


@daftarkan_layanan("susun-gambar")
def susun_gambar(konteks: KonteksPemrosesan) -> None:
    """
    Menyusun gambar dalam kisi beberapa kolom per halaman.

    Parameter formulir:
        kolom, jarak, ukuran.
    """
    daftar_jalur = konteks.jalur_masukan
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    kolom = max(1, min(6, konteks.ambil_bulat("kolom", 2)))
    jarak = max(0.0, konteks.ambil_angka("jarak", 12))
    ukuran = konteks.ambil_pilihan("ukuran", "a4")

    lebar, tinggi = dasar.ukuran_kertas(ukuran, "potret")
    margin = 36.0

    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas as kanvas_reportlab

    tujuan = konteks.direktori_keluaran / f"{akar}-album.pdf"
    lapisan = kanvas_reportlab.Canvas(str(tujuan), pagesize=(lebar, tinggi))
    lapisan.setTitle(dasar.judul_dari_nama_berkas(berkas.nama_asli))

    lebar_sel = (lebar - margin * 2 - jarak * (kolom - 1)) / kolom
    tinggi_sel = lebar_sel

    per_halaman = kolom * max(1, int((tinggi - margin * 2 + jarak) // (tinggi_sel + jarak)))
    per_halaman = max(1, per_halaman)

    for urutan, jalur in enumerate(daftar_jalur):
        posisi_dalam_halaman = urutan % per_halaman
        if posisi_dalam_halaman == 0 and urutan > 0:
            lapisan.showPage()

        baris_ke = posisi_dalam_halaman // kolom
        kolom_ke = posisi_dalam_halaman % kolom

        x = margin + kolom_ke * (lebar_sel + jarak)
        y = tinggi - margin - (baris_ke + 1) * tinggi_sel - baris_ke * jarak

        citra = dasar.buka_gambar(jalur)
        rasio = min(lebar_sel / citra.width, tinggi_sel / citra.height)
        lebar_gambar = citra.width * rasio
        tinggi_gambar = citra.height * rasio

        penampung = dasar.gambar_ke_bytes(citra, "jpg", kualitas=86)
        lapisan.drawImage(
            ImageReader(penampung),
            x + (lebar_sel - lebar_gambar) / 2,
            y + (tinggi_sel - tinggi_gambar) / 2,
            width=lebar_gambar,
            height=tinggi_gambar,
            mask="auto",
        )

        konteks.laporkan(int(10 + ((urutan + 1) / len(daftar_jalur)) * 80), "Menyusun album")

    lapisan.save()

    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))
    konteks.laporkan(96, f"{len(daftar_jalur)} gambar disusun dalam album")
