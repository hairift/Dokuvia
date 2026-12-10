"""
Layanan anotasi dan penyuntingan halaman.

Sebagian besar fungsi menggambar elemen vektor pada lapisan overlay sehingga
hasil tetap tajam. Khusus penanda teks (sorot, garis bawah, coret), hasil
disimpan sebagai anotasi PDF yang sah, bukan sebagai gambar yang menyatu
dengan halaman. Dengan begitu penanda tetap dapat dihapus melalui alat hapus
anotasi dan dapat diratakan melalui alat ratakan anotasi.
"""

from __future__ import annotations

import json
import math

from pypdf import PdfWriter
from pypdf.annotations import AnnotationDictionary
from pypdf.generic import (
    ArrayObject,
    FloatObject,
    NameObject,
    NumberObject,
    RectangleObject,
    TextStringObject,
)
from reportlab.pdfbase.pdfmetrics import stringWidth

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.registri import daftarkan_layanan

MARGIN_DALAM = 36.0

# Pemetaan mode penanda ke subtipe anotasi PDF.
SUBTIPE_PENANDA = {
    "sorot": "/Highlight",
    "garis_bawah": "/Underline",
    "coret": "/StrikeOut",
}


class AnotasiPenanda(AnnotationDictionary):
    """
    Anotasi penanda teks yang sesuai spesifikasi PDF.

    Kelas ini menyusun kamus anotasi dengan subtipe tertentu (sorot, garis
    bawah, atau coret) beserta kotak batas dan titik kuadran agar penanda
    tepat menutupi kata yang dimaksud.
    """

    def __init__(
        self,
        *,
        kotak: tuple[float, float, float, float],
        titik_kuadran: ArrayObject,
        subtipe: str,
        warna: tuple[float, float, float],
        isi: str = "",
    ) -> None:
        super().__init__()
        self[NameObject("/Subtype")] = NameObject(subtipe)
        self[NameObject("/Rect")] = RectangleObject(kotak)
        self[NameObject("/QuadPoints")] = titik_kuadran
        self[NameObject("/C")] = ArrayObject(FloatObject(nilai) for nilai in warna)

        # Tanda 4 berarti anotasi tetap tercetak.
        self[NameObject("/F")] = NumberObject(4)

        if isi:
            self[NameObject("/Contents")] = TextStringObject(isi)


def _warna_dari_hex(kode: str, cadangan: tuple[float, float, float]) -> tuple[float, float, float]:
    """
    Mengubah kode warna heksadesimal menjadi tiga nilai 0 sampai 1.

    Parameter:
        kode: Kode warna, misalnya "#FDE047".
        cadangan: Warna yang dipakai bila kode tidak sah.

    Hasil:
        Pasangan tiga nilai warna.
    """
    bersih = (kode or "").strip().lstrip("#")
    if len(bersih) == 3:
        bersih = "".join(karakter * 2 for karakter in bersih)
    if len(bersih) != 6:
        return cadangan
    try:
        merah = int(bersih[0:2], 16) / 255
        hijau = int(bersih[2:4], 16) / 255
        biru = int(bersih[4:6], 16) / 255
    except ValueError:
        return cadangan
    return (merah, hijau, biru)



def _kotak_dari_posisi(
    lebar: float,
    tinggi: float,
    posisi: str,
    lebar_kotak: float,
    tinggi_kotak: float,
    margin: float = MARGIN_DALAM,
) -> tuple[float, float]:
    """
    Menghitung koordinat kiri bawah kotak berdasarkan posisi bernama.

    Hasil:
        Pasangan koordinat x dan y pada sistem koordinat PDF.
    """
    peta = {
        "kiri_atas": (margin, tinggi - margin - tinggi_kotak),
        "tengah_atas": ((lebar - lebar_kotak) / 2, tinggi - margin - tinggi_kotak),
        "kanan_atas": (lebar - margin - lebar_kotak, tinggi - margin - tinggi_kotak),
        "kiri": (margin, (tinggi - tinggi_kotak) / 2),
        "tengah": ((lebar - lebar_kotak) / 2, (tinggi - tinggi_kotak) / 2),
        "kanan": (lebar - margin - lebar_kotak, (tinggi - tinggi_kotak) / 2),
        "kiri_bawah": (margin, margin),
        "tengah_bawah": ((lebar - lebar_kotak) / 2, margin),
        "kanan_bawah": (lebar - margin - lebar_kotak, margin),
    }
    return peta.get(posisi, peta["tengah"])


def _pecah_teks(teks: str, ukuran: float, lebar_maks: float, font: str = "Helvetica") -> list[str]:
    """
    Memecah teks menjadi baris yang muat dalam lebar tertentu.

    Parameter:
        teks: Teks yang akan dipecah.
        ukuran: Ukuran huruf dalam poin.
        lebar_maks: Lebar maksimum satu baris dalam poin.
        font: Nama font yang dipakai.

    Hasil:
        Daftar baris teks.
    """
    baris_hasil: list[str] = []

    for paragraf in (teks or "").splitlines() or [""]:
        kata_kata = paragraf.split()
        if not kata_kata:
            baris_hasil.append("")
            continue

        baris_saat_ini = ""
        for kata in kata_kata:
            calon = f"{baris_saat_ini} {kata}".strip()
            if stringWidth(calon, font, ukuran) <= lebar_maks or not baris_saat_ini:
                baris_saat_ini = calon
            else:
                baris_hasil.append(baris_saat_ini)
                baris_saat_ini = kata
        if baris_saat_ini:
            baris_hasil.append(baris_saat_ini)

    return baris_hasil


def _simpan(konteks: KonteksPemrosesan, penulis: PdfWriter, akhiran: str) -> None:
    """Menyimpan hasil pemrosesan."""
    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    tujuan = konteks.direktori_keluaran / f"{akar}-{akhiran}.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    total = dasar.verifikasi_pdf(tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=total)


@daftarkan_layanan("tambah-teks")
def tambah_teks(konteks: KonteksPemrosesan) -> None:
    """
    Menambahkan teks pada halaman dokumen.

    Parameter formulir:
        teks, halaman, posisi, ukuran_font, warna, x, y.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    isi_teks = konteks.ambil_teks("teks")
    if not isi_teks:
        raise GalatPemrosesan("Isi teks tidak boleh kosong.")

    ukuran = max(6, konteks.ambil_angka("ukuran_font", 14))
    warna = dasar.warna_rgb(konteks.ambil_teks("warna", "#111827"), (0.07, 0.09, 0.15))
    posisi = konteks.ambil_pilihan("posisi", "tengah")
    dipilih = set(dasar.parse_halaman(konteks.ambil_teks("halaman"), total))
    x_manual = konteks.ambil_angka("x", 0)
    y_manual = konteks.ambil_angka("y", 0)

    penulis = PdfWriter()

    for indeks, halaman in enumerate(pembaca.pages):
        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)

        if (indeks + 1) not in dipilih:
            penulis.add_page(halaman)
            continue

        def gambar(lapisan, lebar_halaman=lebar, tinggi_halaman=tinggi):
            lapisan.setFillColor(warna)
            lapisan.setFont("Helvetica", ukuran)

            baris = _pecah_teks(isi_teks, ukuran, lebar_halaman - (MARGIN_DALAM * 2))
            tinggi_blok = len(baris) * (ukuran * 1.35)

            if x_manual > 0 or y_manual > 0:
                posisi_x = x_manual if x_manual > 0 else MARGIN_DALAM
                posisi_y = tinggi_halaman - y_manual - ukuran if y_manual > 0 else tinggi_halaman / 2
            else:
                posisi_x, posisi_y = _kotak_dari_posisi(
                    lebar_halaman, tinggi_halaman, posisi, lebar_halaman - MARGIN_DALAM * 2, tinggi_blok
                )

            for nomor_baris, isi_baris in enumerate(baris):
                lapisan.drawString(
                    posisi_x, posisi_y - (nomor_baris * ukuran * 1.35), isi_baris
                )

        penulis.add_page(dasar.tempel_ke_salinan(halaman, lebar, tinggi, gambar))
        konteks.laporkan(int(10 + (indeks / total) * 80), "Menambahkan teks")

    _simpan(konteks, penulis, "berteks")


@daftarkan_layanan("tambah-gambar")
def tambah_gambar(konteks: KonteksPemrosesan) -> None:
    """
    Menempelkan gambar pada halaman dokumen.

    Berkas gambar diambil dari berkas masukan kedua.
    """
    from reportlab.lib.utils import ImageReader

    jalur = konteks.masukan(0)
    gambar_pendamping = konteks.berkas_pendamping("image/")

    if not gambar_pendamping:
        raise GalatPemrosesan("Unggah berkas gambar yang akan ditempelkan.")

    jalur_gambar = gambar_pendamping[0].jalur_lengkap
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    lebar_target = max(10.0, konteks.ambil_angka("lebar", 120))
    posisi = konteks.ambil_pilihan("posisi", "tengah")
    opasitas = max(5, min(100, konteks.ambil_angka("opasitas", 100))) / 100
    dipilih = set(dasar.parse_halaman(konteks.ambil_teks("halaman"), total))

    citra = dasar.buka_gambar(jalur_gambar)
    rasio = citra.height / citra.width if citra.width else 1
    tinggi_target = lebar_target * rasio

    penulis = PdfWriter()

    for indeks, halaman in enumerate(pembaca.pages):
        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)

        if (indeks + 1) not in dipilih:
            penulis.add_page(halaman)
            continue

        def gambar(lapisan, lebar_halaman=lebar, tinggi_halaman=tinggi):
            lapisan.saveState()
            lapisan.setFillAlpha(opasitas)
            posisi_x, posisi_y = _kotak_dari_posisi(
                lebar_halaman, tinggi_halaman, posisi, lebar_target, tinggi_target
            )
            lapisan.drawImage(
                ImageReader(str(jalur_gambar)),
                posisi_x,
                posisi_y,
                width=lebar_target,
                height=tinggi_target,
                mask="auto",
                preserveAspectRatio=True,
            )
            lapisan.restoreState()

        penulis.add_page(dasar.tempel_ke_salinan(halaman, lebar, tinggi, gambar))
        konteks.laporkan(int(10 + (indeks / total) * 80), "Menempelkan gambar")

    _simpan(konteks, penulis, "bergambar")


@daftarkan_layanan("tambah-bentuk")
def tambah_bentuk(konteks: KonteksPemrosesan) -> None:
    """Menggambar persegi, elips, atau garis pada halaman."""
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    bentuk = konteks.ambil_pilihan("bentuk", "persegi")
    lebar_kotak = max(4.0, konteks.ambil_angka("lebar", 160))
    tinggi_kotak = max(0.0, konteks.ambil_angka("tinggi", 80))
    tebal = max(0.0, konteks.ambil_angka("tebal_garis", 2))
    warna = dasar.warna_rgb(konteks.ambil_teks("warna", "#3B82F6"), (0.23, 0.51, 0.96))
    opasitas = max(5, min(100, konteks.ambil_angka("opasitas", 100))) / 100
    posisi = konteks.ambil_pilihan("posisi", "tengah")
    dipilih = set(dasar.parse_halaman(konteks.ambil_teks("halaman"), total))

    penulis = PdfWriter()

    for indeks, halaman in enumerate(pembaca.pages):
        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)

        if (indeks + 1) not in dipilih:
            penulis.add_page(halaman)
            continue

        def gambar(lapisan, lebar_halaman=lebar, tinggi_halaman=tinggi):
            lapisan.saveState()
            lapisan.setStrokeColor(warna, alpha=opasitas)
            lapisan.setFillColor(warna, alpha=opasitas * 0.18)
            lapisan.setLineWidth(tebal)

            x, y = _kotak_dari_posisi(
                lebar_halaman, tinggi_halaman, posisi, lebar_kotak, max(tinggi_kotak, tebal)
            )

            if bentuk == "elips":
                lapisan.ellipse(x, y, x + lebar_kotak, y + max(tinggi_kotak, tebal), stroke=1, fill=1)
            elif bentuk == "garis":
                lapisan.line(x, y, x + lebar_kotak, y)
            else:
                lapisan.rect(x, y, lebar_kotak, max(tinggi_kotak, tebal), stroke=1, fill=1)

            lapisan.restoreState()

        penulis.add_page(dasar.tempel_ke_salinan(halaman, lebar, tinggi, gambar))
        konteks.laporkan(int(10 + (indeks / total) * 80), "Menggambar bentuk")

    _simpan(konteks, penulis, "berbentuk")


def _anotasi_penanda(
    konteks: KonteksPemrosesan,
    mode: str,
    akhiran: str,
    warna_bawaan: str,
) -> None:
    """
    Menerapkan penanda teks (sorot, garis bawah, coret).

    Kotak penanda diambil dari posisi kata yang dicari. Bila kata tidak
    ditemukan, area kotak dari parameter posisi yang dipakai. Penanda
    disimpan sebagai anotasi PDF yang sah sehingga dapat dihapus dan
    diratakan oleh alat lain.

    Parameter:
        konteks: Konteks pemrosesan.
        mode: Jenis penanda (sorot, garis_bawah, coret).
        akhiran: Akhiran nama berkas hasil.
        warna_bawaan: Kode warna bawaan.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    kata = konteks.ambil_teks("teks")
    warna = _warna_dari_hex(
        konteks.ambil_teks("warna", warna_bawaan), (1.0, 0.85, 0.2)
    )
    posisi = konteks.ambil_pilihan("posisi", "tengah")
    lebar_area = max(10.0, konteks.ambil_angka("lebar", 200))
    tinggi_area = max(4.0, konteks.ambil_angka("tinggi", 40))
    dipilih = set(dasar.parse_halaman(konteks.ambil_teks("halaman"), total))

    subtipe = SUBTIPE_PENANDA.get(mode, "/Highlight")

    penulis = PdfWriter()
    penulis.append(pembaca)

    jumlah_penanda = 0

    for indeks, halaman in enumerate(pembaca.pages):
        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)
        nomor = indeks + 1

        if nomor not in dipilih:
            continue

        kotak: list[tuple[float, float, float, float]] = []
        if kata:
            kotak = dasar.cari_kotak_teks(jalur, indeks, kata)

        if not kotak:
            # Kata tidak ditemukan, jadi area dari parameter posisi dipakai
            # agar pengguna tetap memperoleh penanda pada tempat yang dipilih.
            x, y = _kotak_dari_posisi(lebar, tinggi, posisi, lebar_area, tinggi_area)
            kotak = [(x, y, x + lebar_area, y + tinggi_area)]

        for kiri, bawah, kanan, atas in kotak:
            if kanan <= kiri or atas <= bawah:
                continue

            # Urutan titik kuadran: kiri atas, kanan atas, kiri bawah, kanan bawah.
            titik = ArrayObject(
                FloatObject(nilai)
                for nilai in (kiri, atas, kanan, atas, kiri, bawah, kanan, bawah)
            )

            penulis.add_annotation(
                indeks,
                AnotasiPenanda(
                    kotak=(kiri, bawah, kanan, atas),
                    titik_kuadran=titik,
                    subtipe=subtipe,
                    warna=warna,
                    isi=kata,
                ),
            )
            jumlah_penanda += 1

        konteks.laporkan(int(10 + (indeks / total) * 80), "Menandai halaman")

    if jumlah_penanda == 0:
        raise GalatPemrosesan(
            "Tidak ada area yang dapat ditandai. Periksa teks target atau posisi penanda."
        )

    _simpan(konteks, penulis, akhiran)


@daftarkan_layanan("sorot-teks")
def sorot_teks(konteks: KonteksPemrosesan) -> None:
    """Menyorot kemunculan kata tertentu pada halaman."""
    _anotasi_penanda(konteks, "sorot", "disorot", "#FDE047")


@daftarkan_layanan("garis-bawah")
def garis_bawah(konteks: KonteksPemrosesan) -> None:
    """Memberi garis bawah pada kata tertentu."""
    _anotasi_penanda(konteks, "garis_bawah", "bergaris-bawah", "#2563EB")


@daftarkan_layanan("coret-teks")
def coret_teks(konteks: KonteksPemrosesan) -> None:
    """Mencoret kata tertentu."""
    _anotasi_penanda(konteks, "coret", "tercoret", "#DC2626")


@daftarkan_layanan("gambar-bebas")
def gambar_bebas(konteks: KonteksPemrosesan) -> None:
    """
    Menggambar goresan bebas pada halaman.

    Goresan dikirim dari kanvas gambar pada formulir dalam bentuk JSON
    berisi daftar garis, masing-masing berisi daftar titik dengan
    koordinat relatif terhadap lebar dan tinggi halaman (0 sampai 1).
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    bahan = konteks.ambil_teks("coretan")
    if not bahan:
        raise GalatPemrosesan("Gambarkan coretan pada kanvas terlebih dahulu.")

    try:
        data = json.loads(bahan)
    except json.JSONDecodeError as galat:
        raise GalatPemrosesan("Data coretan tidak dapat dibaca.") from galat

    garis = data.get("garis", []) if isinstance(data, dict) else []
    if not garis:
        raise GalatPemrosesan("Kanvas kosong. Gambarkan minimal satu goresan.")

    warna = dasar.warna_rgb(konteks.ambil_teks("warna", "#111827"), (0.07, 0.09, 0.15))
    tebal = max(0.5, konteks.ambil_angka("tebal_garis", 2))
    halaman_target = konteks.ambil_teks("halaman")

    penulis = PdfWriter()

    for indeks, halaman in enumerate(pembaca.pages):
        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)

        def gambar(lapisan, lebar_halaman=lebar, tinggi_halaman=tinggi, nomor=indeks + 1):
            lapisan.saveState()
            lapisan.setStrokeColor(warna)
            lapisan.setLineWidth(tebal)
            lapisan.setLineCap(1)
            lapisan.setLineJoin(1)

            for satu_garis in garis:
                titik = satu_garis.get("titik", []) if isinstance(satu_garis, dict) else satu_garis
                if len(titik) < 2:
                    continue
                jalur_gores = lapisan.beginPath()
                for urutan, koordinat in enumerate(titik):
                    x = float(koordinat.get("x", 0)) * lebar_halaman
                    y = tinggi_halaman - (float(koordinat.get("y", 0)) * tinggi_halaman)
                    if urutan == 0:
                        jalur_gores.moveTo(x, y)
                    else:
                        jalur_gores.lineTo(x, y)
                lapisan.drawPath(jalur_gores, stroke=1, fill=0)

            lapisan.restoreState()

        if halaman_target and str(indeks + 1) not in halaman_target.replace(" ", ""):
            penulis.add_page(halaman)
            continue

        penulis.add_page(dasar.tempel_ke_salinan(halaman, lebar, tinggi, gambar))
        konteks.laporkan(int(10 + (indeks / total) * 80), "Menggambar coretan")

    _simpan(konteks, penulis, "bercoretan")


@daftarkan_layanan("catatan-lengket")
def catatan_lengket(konteks: KonteksPemrosesan) -> None:
    """
    Menambahkan catatan berbentuk kartu pada halaman.

    Catatan disimpan sebagai anotasi teks bebas (FreeText) sehingga tampil
    sebagai kotak berwarna berisi teks, tetap dapat dihapus, dan dapat
    diratakan seperti anotasi lain.
    """
    from pypdf.annotations import FreeText

    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    isi = konteks.ambil_teks("teks", "Catatan")
    posisi = konteks.ambil_pilihan("posisi", "kanan_atas")
    kode_latar = konteks.ambil_teks("warna", "#FDE68A")
    ukuran = 9.0
    lebar_kotak = max(80.0, konteks.ambil_angka("lebar", 190))
    tinggi_kotak = max(40.0, konteks.ambil_angka("tinggi", 70))
    dipilih = set(dasar.parse_halaman(konteks.ambil_teks("halaman"), total))

    penulis = PdfWriter()
    penulis.append(pembaca)

    jumlah_catatan = 0

    for indeks, halaman in enumerate(pembaca.pages):
        if (indeks + 1) not in dipilih:
            continue

        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)
        x, y = _kotak_dari_posisi(lebar, tinggi, posisi, lebar_kotak, tinggi_kotak)

        penulis.add_annotation(
            indeks,
            FreeText(
                text=isi,
                rect=(x, y, x + lebar_kotak, y + tinggi_kotak),
                font_size=f"{ukuran:g}pt",
                font_color="78350F",
                background_color=kode_latar.lstrip("#") or "FDE68A",
                border_color="D97706",
            ),
        )
        jumlah_catatan += 1

        konteks.laporkan(int(10 + (indeks / total) * 80), "Menambahkan catatan")

    if jumlah_catatan == 0:
        raise GalatPemrosesan("Tidak ada halaman yang dipilih untuk diberi catatan.")

    _simpan(konteks, penulis, "bercatatan")


@daftarkan_layanan("komentar")
def komentar(konteks: KonteksPemrosesan) -> None:
    """
    Menambahkan komentar PDF asli pada area tertentu.

    Berbeda dengan catatan lengket, komentar ini tersimpan sebagai
    anotasi PDF sehingga dapat dibaca oleh aplikasi pembaca PDF lain.
    """
    from pypdf.annotations import Text

    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    isi = konteks.ambil_teks("teks", "Komentar")
    posisi = konteks.ambil_pilihan("posisi", "kanan_atas")
    dipilih = set(dasar.parse_halaman(konteks.ambil_teks("halaman"), total))

    penulis = PdfWriter()
    penulis.append(pembaca)

    for indeks in range(total):
        if (indeks + 1) not in dipilih:
            continue

        halaman = penulis.pages[indeks]
        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)

        x, y = _kotak_dari_posisi(lebar, tinggi, posisi, 24, 24)
        anotasi = Text(
            text=isi,
            rect=(x, y, x + 24, y + 24),
            open=False,
        )
        penulis.add_annotation(indeks, anotasi)

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    tujuan = konteks.direktori_keluaran / f"{akar}-berkomentar.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))


@daftarkan_layanan("tambah-tautan")
def tambah_tautan(konteks: KonteksPemrosesan) -> None:
    """Menambahkan area tautan yang dapat diklik pada halaman."""
    from pypdf.annotations import Link

    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    url = konteks.ambil_teks("url")
    if not url.startswith(("http://", "https://", "mailto:")):
        raise GalatPemrosesan("Alamat tautan harus dimulai dengan http://, https://, atau mailto:.")

    x = max(0.0, konteks.ambil_angka("x", 72))
    y = max(0.0, konteks.ambil_angka("y", 72))
    lebar_kotak = max(10.0, konteks.ambil_angka("lebar", 200))
    tinggi_kotak = max(6.0, konteks.ambil_angka("tinggi", 24))
    dipilih = set(dasar.parse_halaman(konteks.ambil_teks("halaman"), total))

    penulis = PdfWriter()
    penulis.append(pembaca)

    for indeks in range(total):
        if (indeks + 1) not in dipilih:
            continue
        halaman = penulis.pages[indeks]
        tinggi = float(halaman.mediabox.height)
        kotak = (x, tinggi - y - tinggi_kotak, x + lebar_kotak, tinggi - y)
        penulis.add_annotation(indeks, Link(rect=kotak, url=url))

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    tujuan = konteks.direktori_keluaran / f"{akar}-bertautan.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))


@daftarkan_layanan("hapus-anotasi")
def hapus_anotasi(konteks: KonteksPemrosesan) -> None:
    """
    Menghapus anotasi dari dokumen.

    Parameter formulir:
        jenis: Kelompok anotasi yang dihapus (semua, teks, tautan, formulir).
    """
    from pypdf.generic import ArrayObject

    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    jenis = konteks.ambil_pilihan("jenis", "semua")

    pemetaan_subtipe = {
        "teks": {"/Text", "/Highlight", "/Underline", "/StrikeOut", "/Squiggly", "/FreeText", "/Popup"},
        "tautan": {"/Link"},
        "formulir": {"/Widget"},
    }

    penulis = PdfWriter()
    penulis.append(pembaca)
    dihapus = 0

    for halaman in penulis.pages:
        anotasi = halaman.get("/Annots")
        if not anotasi:
            continue

        daftar_baru = ArrayObject()
        for rujukan in anotasi:
            objek = rujukan.get_object()
            subtipe = objek.get("/Subtype")

            if jenis == "semua":
                dihapus += 1
                continue

            if subtipe in pemetaan_subtipe.get(jenis, set()):
                dihapus += 1
                continue

            daftar_baru.append(rujukan)

        if len(daftar_baru) == 0:
            if "/Annots" in halaman:
                del halaman["/Annots"]
        else:
            halaman["/Annots"] = daftar_baru

    if dihapus == 0:
        raise GalatPemrosesan("Tidak ada anotasi yang sesuai untuk dihapus pada dokumen ini.")

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    tujuan = konteks.direktori_keluaran / f"{akar}-tanpa-anotasi.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))


@daftarkan_layanan("ratakan-anotasi")
def ratakan_anotasi(konteks: KonteksPemrosesan) -> None:
    """
    Meratakan anotasi menjadi bagian dari isi halaman.

    Halaman yang memiliki anotasi dirender ulang beserta tampilan
    anotasinya, sehingga anotasi menyatu dengan halaman dan tidak lagi
    dapat diubah. Halaman tanpa anotasi dipertahankan dalam bentuk vektor
    agar teksnya tetap dapat dipilih.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    penulis = PdfWriter()
    diratakan = 0

    for indeks, halaman in enumerate(pembaca.pages):
        if indeks % 10 == 0:
            konteks.laporkan(int(10 + (indeks / total) * 80), "Meratakan anotasi")

        if not halaman.get("/Annots"):
            penulis.add_page(halaman)
            continue

        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)

        try:
            gambar = dasar.render_halaman(jalur, indeks, dpi=150)
            penulis.add_page(dasar.halaman_dari_gambar(gambar, lebar, tinggi))
            diratakan += 1
        except GalatPemrosesan:
            penulis.add_page(halaman)

    if diratakan == 0:
        raise GalatPemrosesan("Tidak ada halaman beranotasi yang dapat diratakan.")

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    tujuan = konteks.direktori_keluaran / f"{akar}-diratakan.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))

    konteks.laporkan(95, f"{diratakan} halaman beranotasi diratakan")
