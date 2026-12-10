"""
Layanan penambahan elemen visual pada halaman.

Mencakup nomor halaman, header dan footer, serta tanda air (watermark).
Semua elemen digambar pada lapisan overlay vektor sehingga tetap tajam
pada berbagai tingkat perbesaran.
"""

from __future__ import annotations

from datetime import date

from pypdf import PdfWriter
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.registri import daftarkan_layanan

# Pemetaan posisi ke faktor horizontal dan vertikal pada halaman.
POSISI_FRAGMEN = {
    "kiri_atas": (0.0, 1.0),
    "tengah_atas": (0.5, 1.0),
    "kanan_atas": (1.0, 1.0),
    "kiri": (0.0, 0.5),
    "tengah": (0.5, 0.5),
    "kanan": (1.0, 0.5),
    "kiri_bawah": (0.0, 0.0),
    "tengah_bawah": (0.5, 0.0),
    "kanan_bawah": (1.0, 0.0),
}

ANGKA_ROMAWI = [
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
    (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
    (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
]


def ke_romawi(angka: int) -> str:
    """Mengubah bilangan bulat menjadi angka Romawi huruf kecil."""
    if angka <= 0:
        return "0"

    hasil = []
    sisa = angka
    for nilai, simbol in ANGKA_ROMAWI:
        while sisa >= nilai:
            hasil.append(simbol)
            sisa -= nilai
    return "".join(hasil).lower()


def _hitung_posisi(
    posisi: str, lebar: float, tinggi: float, lebar_teks: float, tinggi_teks: float, margin: float
) -> tuple[float, float]:
    """
    Menghitung koordinat gambar teks berdasarkan posisi yang dipilih.

    Hasil:
        Pasangan koordinat x dan y pada sistem koordinat PDF (asal kiri bawah).
    """
    faktor_x, faktor_y = POSISI_FRAGMEN.get(posisi, (0.5, 0.5))

    if faktor_x == 0.0:
        x = margin
    elif faktor_x == 1.0:
        x = lebar - margin - lebar_teks
    else:
        x = (lebar - lebar_teks) / 2

    if faktor_y == 0.0:
        y = margin
    elif faktor_y == 1.0:
        y = tinggi - margin - tinggi_teks
    else:
        y = (tinggi - tinggi_teks) / 2

    return x, y


def _simpan(konteks: KonteksPemrosesan, penulis: PdfWriter, akhiran: str) -> None:
    """Menyimpan hasil ke berkas keluaran."""
    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    tujuan = konteks.direktori_keluaran / f"{akar}-{akhiran}.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    total = dasar.verifikasi_pdf(tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=total)


@daftarkan_layanan("nomor-halaman")
def nomor_halaman(konteks: KonteksPemrosesan) -> None:
    """
    Menambahkan nomor halaman pada setiap halaman.

    Parameter formulir:
        format: Pola penomoran.
        mulai_dari: Nomor awal.
        posisi: Letak nomor pada halaman.
        ukuran_font: Ukuran huruf dalam poin.
        warna: Warna teks nomor.
        margin: Jarak dari tepi halaman.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    format_nomor = konteks.ambil_pilihan("format", "angka")
    mulai = max(1, konteks.ambil_bulat("mulai_dari", 1))
    posisi = konteks.ambil_pilihan("posisi", "tengah_bawah")
    ukuran = max(6, konteks.ambil_angka("ukuran_font", 10))
    warna = dasar.warna_rgb(konteks.ambil_teks("warna", "#334155"), (0.2, 0.25, 0.33))
    margin = max(6.0, konteks.ambil_angka("margin", 28))

    penulis = PdfWriter()

    for indeks, halaman in enumerate(pembaca.pages):
        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)
        nomor = mulai + indeks
        total_bernomor = mulai + total - 1

        if format_nomor == "angka_total":
            teks = f"{nomor} / {total_bernomor}"
        elif format_nomor == "halaman_angka":
            teks = f"Halaman {nomor}"
        elif format_nomor == "romawi":
            teks = ke_romawi(nomor)
        else:
            teks = str(nomor)

        def gambar(lapisan, lebar_halaman=lebar, tinggi_halaman=tinggi, isi=teks):
            lapisan.setFont("Helvetica", ukuran)
            lapisan.setFillColor(warna)
            lebar_teks = stringWidth(isi, "Helvetica", ukuran)
            x, y = _hitung_posisi(
                posisi, lebar_halaman, tinggi_halaman, lebar_teks, ukuran, margin
            )
            lapisan.drawString(x, y, isi)

        halaman_baru = dasar.tempel_ke_salinan(halaman, lebar, tinggi, gambar)
        penulis.add_page(halaman_baru)

        if indeks % 25 == 0:
            konteks.laporkan(int(10 + (indeks / total) * 80), "Menambahkan nomor halaman")

    _simpan(konteks, penulis, "bernomor")


@daftarkan_layanan("header-footer")
def header_footer(konteks: KonteksPemrosesan) -> None:
    """
    Menambahkan teks header dan footer.

    Parameter formulir:
        teks_header, teks_footer: Isi teks. Mendukung {judul}, {tanggal}, {halaman}.
        posisi_header, posisi_footer: Perataan teks.
        ukuran_font, warna, garis_pemisah.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    teks_header = konteks.ambil_teks("teks_header")
    teks_footer = konteks.ambil_teks("teks_footer")

    if not teks_header and not teks_footer:
        raise GalatPemrosesan("Isi minimal salah satu teks header atau footer.")

    ukuran = max(6, konteks.ambil_angka("ukuran_font", 9))
    warna = dasar.warna_rgb(konteks.ambil_teks("warna", "#64748B"), (0.39, 0.45, 0.55))
    garis = konteks.ambil_boolean("garis_pemisah", True)
    posisi_header = konteks.ambil_pilihan("posisi_header", "tengah")
    posisi_footer = konteks.ambil_pilihan("posisi_footer", "tengah")
    judul = dasar.judul_dari_nama_berkas(konteks.nama_masukan[0])
    tanggal = date.today().strftime("%d/%m/%Y")
    margin = 24.0

    penulis = PdfWriter()

    for indeks, halaman in enumerate(pembaca.pages):
        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)
        nomor = indeks + 1

        def ganti_placeholder(teks: str) -> str:
            return (
                teks.replace("{judul}", judul)
                .replace("{tanggal}", tanggal)
                .replace("{halaman}", str(nomor))
                .replace("{total}", str(total))
            )

        def gambar(lapisan, lebar_halaman=lebar, tinggi_halaman=tinggi, no=nomor):
            lapisan.setFont("Helvetica", ukuran)
            lapisan.setFillColor(warna)
            lapisan.setStrokeColor(warna)
            lapisan.setLineWidth(0.5)

            if teks_header:
                isi = ganti_placeholder(teks_header)
                lebar_teks = stringWidth(isi, "Helvetica", ukuran)
                x, _ = _hitung_posisi(
                    f"{posisi_header}_atas", lebar_halaman, tinggi_halaman, lebar_teks, ukuran, margin
                )
                lapisan.drawString(x, tinggi_halaman - margin - ukuran, isi)
                if garis:
                    lapisan.line(margin, tinggi_halaman - margin - ukuran - 6, lebar_halaman - margin, tinggi_halaman - margin - ukuran - 6)

            if teks_footer:
                isi = ganti_placeholder(teks_footer)
                lebar_teks = stringWidth(isi, "Helvetica", ukuran)
                x, _ = _hitung_posisi(
                    f"{posisi_footer}_bawah", lebar_halaman, tinggi_halaman, lebar_teks, ukuran, margin
                )
                lapisan.drawString(x, margin, isi)
                if garis:
                    lapisan.line(margin, margin + ukuran + 6, lebar_halaman - margin, margin + ukuran + 6)

        halaman_baru = dasar.tempel_ke_salinan(halaman, lebar, tinggi, gambar)
        penulis.add_page(halaman_baru)

        if indeks % 25 == 0:
            konteks.laporkan(int(10 + (indeks / total) * 80), "Menambahkan header dan footer")

    _simpan(konteks, penulis, "berheader")


@daftarkan_layanan("watermark")
def watermark(konteks: KonteksPemrosesan) -> None:
    """
    Menambahkan tanda air pada halaman.

    Parameter formulir:
        teks: Isi tanda air.
        posisi, ukuran_font, warna, opasitas.
        miring: Memiringkan tanda air 45 derajat.
        berulang: Mengulang tanda air di seluruh halaman.
        halaman: Halaman yang diberi tanda air.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    teks = konteks.ambil_teks("teks", "RAHASIA")
    if not teks:
        raise GalatPemrosesan("Isi teks tanda air terlebih dahulu.")

    posisi = konteks.ambil_pilihan("posisi", "tengah")
    ukuran = max(8, konteks.ambil_angka("ukuran_font", 54))
    opasitas = max(5, min(100, konteks.ambil_angka("opasitas", 18))) / 100
    miring = konteks.ambil_boolean("miring", True)
    berulang = konteks.ambil_boolean("berulang", False)
    dipilih = set(dasar.parse_halaman(konteks.ambil_teks("halaman"), total))

    dasar_warna = dasar.warna_rgb(konteks.ambil_teks("warna", "#3B82F6"), (0.23, 0.51, 0.96))

    penulis = PdfWriter()

    for indeks, halaman in enumerate(pembaca.pages):
        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)

        if (indeks + 1) not in dipilih:
            penulis.add_page(halaman)
            continue

        def gambar(lapisan, lebar_halaman=lebar, tinggi_halaman=tinggi):
            lapisan.saveState()
            lapisan.setFillColor(dasar_warna, alpha=opasitas)
            lapisan.setFont("Helvetica-Bold", ukuran)

            if berulang:
                langkah_x = lebar_halaman / 2
                langkah_y = tinggi_halaman / 3
                for baris in range(3):
                    for kolom in range(2):
                        lapisan.saveState()
                        x = (kolom * langkah_x) + langkah_x / 2
                        y = (baris * langkah_y) + langkah_y / 2
                        lapisan.translate(x, y)
                        if miring:
                            lapisan.rotate(35)
                        lebar_teks = stringWidth(teks, "Helvetica-Bold", ukuran)
                        lapisan.drawCentredString(0, 0, teks)
                        lapisan.restoreState()
            else:
                lebar_teks = stringWidth(teks, "Helvetica-Bold", ukuran)
                x, y = _hitung_posisi(
                    posisi, lebar_halaman, tinggi_halaman, lebar_teks, ukuran, 24
                )
                if miring:
                    lapisan.translate(x + lebar_teks / 2, y + ukuran / 2)
                    lapisan.rotate(35)
                    lapisan.drawCentredString(0, 0, teks)
                else:
                    lapisan.drawString(x, y, teks)

            lapisan.restoreState()

        halaman_baru = dasar.tempel_ke_salinan(halaman, lebar, tinggi, gambar)
        penulis.add_page(halaman_baru)

        if indeks % 20 == 0:
            konteks.laporkan(int(10 + (indeks / total) * 80), "Menambahkan tanda air")

    _simpan(konteks, penulis, "watermark")
