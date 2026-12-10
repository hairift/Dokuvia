"""
Layanan penyuntingan langsung dari editor visual.

Editor mengirim daftar suntingan dalam bentuk JSON. Setiap suntingan
berisi jenis, nomor halaman, dan koordinat dalam satuan poin dengan
titik asal di kiri atas halaman. Modul ini menggambar seluruh suntingan
pada lapisan overlay sehingga dokumen asli tidak diubah isinya.
"""

from __future__ import annotations

import json
import math

from pypdf import PdfWriter
from reportlab.pdfbase.pdfmetrics import stringWidth

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.registri import Alat, Parameter, daftarkan_alat, daftarkan_layanan

daftarkan_alat(
    Alat(
        kode="sunting-langsung",
        nama="Suntingan Editor",
        ringkasan="Menerapkan suntingan dari editor visual Dokuvia.",
        kategori="sunting",
        ikon="pen-tool",
        masukan=("pdf",),
        parameter=(
            Parameter(
                nama="suntingan",
                label="Daftar suntingan",
                jenis="teks_panjang",
                bawaan="[]",
            ),
        ),
        tersembunyi=True,
    )
)

JENIS_TEKS = {"teks", "catatan"}
JENIS_KOTAK = {"kotak", "elips", "garis", "sorot", "garis_bawah", "coret"}


def _warna(nilai, bawaan=(0.06, 0.09, 0.16)):
    """Mengubah kode warna menjadi objek warna ReportLab."""
    return dasar.warna_rgb(nilai, bawaan)


def _pecah_teks(teks: str, ukuran: float, lebar: float) -> list[str]:
    """Memecah teks agar muat dalam lebar tertentu."""
    baris: list[str] = []

    for paragraf in (teks or "").splitlines() or [""]:
        kata = paragraf.split()
        if not kata:
            baris.append("")
            continue

        aktif = ""
        for satu_kata in kata:
            calon = f"{aktif} {satu_kata}".strip()
            if stringWidth(calon, "Helvetica", ukuran) <= lebar or not aktif:
                aktif = calon
            else:
                baris.append(aktif)
                aktif = satu_kata
        if aktif:
            baris.append(aktif)

    return baris


def _gambar_suntingan(lapisan, suntingan: dict, tinggi_halaman: float, direktori) -> None:
    """
    Menggambar satu suntingan pada lapisan.

    Parameter:
        lapisan: Kanvas ReportLab.
        suntingan: Data satu suntingan.
        tinggi_halaman: Tinggi halaman dalam poin untuk konversi koordinat.
        direktori: Direktori kerja untuk mencari berkas gambar.
    """
    jenis = suntingan.get("jenis", "teks")
    x = float(suntingan.get("x", 0) or 0)
    y_atas = float(suntingan.get("y", 0) or 0)
    lebar = max(0.0, float(suntingan.get("lebar", 0) or 0))
    tinggi = max(0.0, float(suntingan.get("tinggi", 0) or 0))
    warna = _warna(suntingan.get("warna", "#111827"))
    opasitas = max(0.05, min(1.0, float(suntingan.get("opasitas", 1) or 1)))

    # Ubah koordinat dari kiri atas menjadi kiri bawah.
    y = tinggi_halaman - y_atas - tinggi

    lapisan.saveState()

    if jenis == "teks":
        ukuran = max(4.0, float(suntingan.get("ukuran_font", 14) or 14))
        lapisan.setFillColor(warna, alpha=opasitas)
        lapisan.setFont("Helvetica", ukuran)
        lebar_teks = lebar if lebar > 10 else 400
        baris = _pecah_teks(suntingan.get("teks", ""), ukuran, lebar_teks)
        for nomor, isi in enumerate(baris):
            lapisan.drawString(x, tinggi_halaman - y_atas - ukuran - (nomor * ukuran * 1.35), isi)

    elif jenis == "catatan":
        ukuran = max(4.0, float(suntingan.get("ukuran_font", 9) or 9))
        baris = _pecah_teks(suntingan.get("teks", "Catatan"), ukuran, max(lebar - 16, 40))
        tinggi_kotak = max(tinggi, len(baris) * ukuran * 1.4 + 16)
        y = tinggi_halaman - y_atas - tinggi_kotak

        lapisan.setFillColor(warna, alpha=0.9)
        lapisan.setStrokeColor(_warna("#D97706"), alpha=0.8)
        lapisan.setLineWidth(0.8)
        lapisan.roundRect(x, y, max(lebar, 90), tinggi_kotak, 4, stroke=1, fill=1)

        lapisan.setFillColor(_warna("#78350F"))
        lapisan.setFont("Helvetica", ukuran)
        for nomor, isi in enumerate(baris):
            lapisan.drawString(x + 8, y + tinggi_kotak - 14 - (nomor * ukuran * 1.4), isi)

    elif jenis == "kotak":
        lapisan.setStrokeColor(warna, alpha=opasitas)
        lapisan.setFillColor(warna, alpha=opasitas * 0.15)
        lapisan.setLineWidth(float(suntingan.get("tebal", 1.5) or 1.5))
        lapisan.rect(x, y, lebar, tinggi, stroke=1, fill=1)

    elif jenis == "elips":
        lapisan.setStrokeColor(warna, alpha=opasitas)
        lapisan.setFillColor(warna, alpha=opasitas * 0.15)
        lapisan.setLineWidth(float(suntingan.get("tebal", 1.5) or 1.5))
        lapisan.ellipse(x, y, x + lebar, y + tinggi, stroke=1, fill=1)

    elif jenis == "garis":
        lapisan.setStrokeColor(warna, alpha=opasitas)
        lapisan.setLineWidth(float(suntingan.get("tebal", 2) or 2))
        lapisan.line(x, y, x + lebar, y + tinggi)

    elif jenis == "sorot":
        lapisan.setFillColor(warna, alpha=min(0.55, opasitas))
        lapisan.rect(x, y, lebar, max(tinggi, 8), stroke=0, fill=1)

    elif jenis == "garis_bawah":
        lapisan.setStrokeColor(warna, alpha=opasitas)
        lapisan.setLineWidth(2)
        lapisan.line(x, y, x + lebar, y)

    elif jenis == "coret":
        lapisan.setStrokeColor(warna, alpha=opasitas)
        lapisan.setLineWidth(1.5)
        lapisan.line(x, y + tinggi / 2, x + lebar, y + tinggi / 2)

    elif jenis == "gambar":
        from reportlab.lib.utils import ImageReader

        jalur_gambar = suntingan.get("sumber", "")
        kandidat = direktori / jalur_gambar if jalur_gambar else None

        if kandidat and kandidat.is_file():
            lebar_gambar = lebar or 120
            tinggi_gambar = tinggi or lebar_gambar
            lapisan.setFillAlpha(opasitas)
            lapisan.drawImage(
                ImageReader(str(kandidat)),
                x,
                y,
                width=lebar_gambar,
                height=tinggi_gambar,
                mask="auto",
                preserveAspectRatio=True,
            )

    elif jenis == "coretan":
        titik = suntingan.get("titik", [])
        if len(titik) >= 2:
            lapisan.setStrokeColor(warna, alpha=opasitas)
            lapisan.setLineWidth(float(suntingan.get("tebal", 2) or 2))
            lapisan.setLineCap(1)
            lapisan.setLineJoin(1)
            jalur = lapisan.beginPath()
            for urutan, koordinat in enumerate(titik):
                px = float(koordinat.get("x", 0))
                py = tinggi_halaman - float(koordinat.get("y", 0))
                if urutan == 0:
                    jalur.moveTo(px, py)
                else:
                    jalur.lineTo(px, py)
            lapisan.drawPath(jalur, stroke=1, fill=0)

    lapisan.restoreState()


@daftarkan_layanan("sunting-langsung")
def sunting_langsung(konteks: KonteksPemrosesan) -> None:
    """
    Menerapkan seluruh suntingan editor pada dokumen.

    Parameter formulir:
        suntingan: Daftar suntingan dalam bentuk JSON.
    """
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    bahan = konteks.ambil_teks("suntingan") or "[]"

    try:
        daftar = json.loads(bahan)
    except json.JSONDecodeError as galat:
        raise GalatPemrosesan("Data suntingan tidak dapat dibaca.") from galat

    if not isinstance(daftar, list) or not daftar:
        raise GalatPemrosesan(
            "Belum ada suntingan yang diterapkan. Tambahkan teks, bentuk, atau tanda pada halaman."
        )

    # Kelompokkan suntingan berdasarkan halaman.
    per_halaman: dict[int, list[dict]] = {}
    for butir in daftar:
        try:
            nomor = int(butir.get("halaman", 1))
        except (TypeError, ValueError):
            nomor = 1
        per_halaman.setdefault(nomor, []).append(butir)

    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)
    penulis = PdfWriter()

    for indeks, halaman in enumerate(pembaca.pages):
        nomor = indeks + 1
        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)

        if nomor not in per_halaman:
            penulis.add_page(halaman)
            continue

        # Callback overlay selalu menerima tiga argumen: kanvas, lebar, tinggi.
        # Nilai per halaman dibekukan lewat argumen bawaan agar setiap halaman
        # memakai daftar suntingannya sendiri.
        def gambar(
            lapisan,
            _lebar_halaman,
            _tinggi_halaman,
            daftar_suntingan=per_halaman[nomor],
            tinggi_halaman=tinggi,
        ):
            for suntingan in daftar_suntingan:
                _gambar_suntingan(lapisan, suntingan, tinggi_halaman, konteks.direktori_kerja)

        penulis.add_page(dasar.tempel_ke_salinan(halaman, lebar, tinggi, gambar))
        konteks.laporkan(
            int(10 + ((indeks + 1) / total) * 80), f"Menerapkan suntingan halaman {nomor}"
        )

    tujuan = konteks.direktori_keluaran / f"{akar}-tersunting.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))

    konteks.laporkan(96, f"{len(daftar)} suntingan diterapkan pada {len(per_halaman)} halaman")
