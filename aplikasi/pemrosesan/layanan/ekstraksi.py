"""
Layanan ekstraksi isi dokumen.

Mencakup ekstraksi teks, gambar, tabel, lampiran, pratinjau halaman,
serta konversi ke format teks terstruktur seperti TXT, Markdown, JSON,
dan HTML.
"""

from __future__ import annotations

import csv
import html
import io
import json
import zipfile
from pathlib import Path

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.registri import daftarkan_layanan


def _teks_terpilih(konteks: KonteksPemrosesan, jalur) -> list[tuple[int, str]]:
    """
    Mengambil teks halaman sesuai pilihan pengguna.

    Hasil:
        Daftar pasangan nomor halaman dan teksnya.
    """
    semua = dasar.teks_seluruh_halaman(jalur)
    total = len(semua)
    dipilih = dasar.parse_halaman(konteks.ambil_teks("halaman"), total)

    return [(nomor, dasar.normalisasi_teks(semua[nomor - 1])) for nomor in dipilih]


def _tulis_berkas(
    konteks: KonteksPemrosesan, nama: str, isi: str, tipe_mime: str = "text/plain"
) -> Path:
    """Menulis berkas teks ke direktori keluaran."""
    tujuan = konteks.direktori_keluaran / dasar.nama_berkas_aman(nama, "hasil.txt")
    tujuan.write_text(isi, encoding="utf-8")
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, tipe_mime=tipe_mime)
    return tujuan


def _ke_markdown(daftar: list[tuple[int, str]], judul: str) -> str:
    """Menyusun teks halaman menjadi dokumen Markdown."""
    bagian = [f"# {judul}", ""]

    for nomor, teks in daftar:
        bagian.append(f"## Halaman {nomor}")
        bagian.append("")
        bagian.append(teks or "_Halaman ini tidak memiliki teks yang dapat diekstrak._")
        bagian.append("")

    return "\n".join(bagian)


def _ke_json(daftar: list[tuple[int, str]], judul: str) -> str:
    """Menyusun teks halaman menjadi JSON terstruktur."""
    data = {
        "judul": judul,
        "jumlah_halaman": len(daftar),
        "halaman": [
            {
                "nomor": nomor,
                "teks": teks,
                "jumlah_karakter": len(teks),
                "jumlah_kata": len(teks.split()),
            }
            for nomor, teks in daftar
        ],
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def _ke_html(daftar: list[tuple[int, str]], judul: str) -> str:
    """Menyusun teks halaman menjadi dokumen HTML mandiri."""
    bagian = [
        "<!DOCTYPE html>",
        '<html lang="id">',
        "<head>",
        '<meta charset="utf-8">',
        f"<title>{html.escape(judul)}</title>",
        "<style>",
        "body{font-family:system-ui,-apple-system,'Segoe UI',sans-serif;max-width:820px;"
        "margin:48px auto;padding:0 24px;line-height:1.7;color:#0F172A}",
        "h1{font-size:1.8rem;letter-spacing:-.02em}",
        "h2{font-size:1.1rem;margin-top:2.5rem;color:#3B82F6}",
        "p{white-space:pre-wrap;margin:.6rem 0}",
        ".kosong{color:#94A3B8;font-style:italic}",
        "</style>",
        "</head>",
        "<body>",
        f"<h1>{html.escape(judul)}</h1>",
    ]

    for nomor, teks in daftar:
        bagian.append(f"<h2>Halaman {nomor}</h2>")
        if teks:
            bagian.append(f"<p>{html.escape(teks)}</p>")
        else:
            bagian.append('<p class="kosong">Halaman ini tidak memiliki teks.</p>')

    bagian.extend(["</body>", "</html>"])
    return "\n".join(bagian)


@daftarkan_layanan("ekstrak-teks")
def ekstrak_teks(konteks: KonteksPemrosesan) -> None:
    """
    Mengambil teks dari lapisan dokumen.

    Parameter formulir:
        halaman: Halaman yang diekstrak.
        format_keluaran: teks, markdown, atau json.
    """
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)
    judul = dasar.judul_dari_nama_berkas(berkas.nama_asli)

    daftar = _teks_terpilih(konteks, jalur)

    if not any(teks for _, teks in daftar):
        raise GalatPemrosesan(
            "Dokumen ini tidak memiliki lapisan teks. Gunakan alat OCR PDF untuk "
            "mengenali teks pada dokumen pindaian."
        )

    format_keluaran = konteks.ambil_pilihan("format_keluaran", "teks")

    if format_keluaran == "markdown":
        _tulis_berkas(konteks, f"{akar}.md", _ke_markdown(daftar, judul), "text/markdown")
    elif format_keluaran == "json":
        _tulis_berkas(konteks, f"{akar}.json", _ke_json(daftar, judul), "application/json")
    else:
        isi = "\n\n".join(
            f"--- Halaman {nomor} ---\n\n{teks or '(tanpa teks)'}" for nomor, teks in daftar
        )
        _tulis_berkas(konteks, f"{akar}.txt", isi)

    total_kata = sum(len(teks.split()) for _, teks in daftar)
    konteks.laporkan(96, f"{total_kata} kata diekstrak dari {len(daftar)} halaman")


@daftarkan_layanan("pdf-ke-txt")
def pdf_ke_txt(konteks: KonteksPemrosesan) -> None:
    """Mengubah PDF menjadi berkas teks biasa."""
    konteks.parameter["format_keluaran"] = "teks"
    ekstrak_teks(konteks)


@daftarkan_layanan("pdf-ke-markdown")
def pdf_ke_markdown(konteks: KonteksPemrosesan) -> None:
    """Mengubah PDF menjadi Markdown."""
    konteks.parameter["format_keluaran"] = "markdown"
    ekstrak_teks(konteks)


@daftarkan_layanan("pdf-ke-json")
def pdf_ke_json(konteks: KonteksPemrosesan) -> None:
    """Mengubah PDF menjadi JSON terstruktur."""
    konteks.parameter["format_keluaran"] = "json"
    ekstrak_teks(konteks)


@daftarkan_layanan("pdf-ke-html")
def pdf_ke_html(konteks: KonteksPemrosesan) -> None:
    """Mengubah PDF menjadi halaman HTML mandiri."""
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)
    judul = dasar.judul_dari_nama_berkas(berkas.nama_asli)

    daftar = _teks_terpilih(konteks, jalur)
    _tulis_berkas(konteks, f"{akar}.html", _ke_html(daftar, judul), "text/html")
    konteks.laporkan(96, f"HTML terbentuk dari {len(daftar)} halaman")


@daftarkan_layanan("teks-per-halaman")
def teks_per_halaman(konteks: KonteksPemrosesan) -> None:
    """
    Memisahkan teks untuk setiap halaman.

    Parameter formulir:
        pisah_berkas: Menyimpan setiap halaman sebagai berkas terpisah.
    """
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    semua = dasar.teks_seluruh_halaman(jalur)
    pisah = konteks.ambil_boolean("pisah_berkas")

    if pisah:
        for nomor, teks in enumerate(semua, start=1):
            _tulis_berkas(konteks, f"{akar}-halaman-{nomor:03d}.txt", dasar.normalisasi_teks(teks))
            konteks.laporkan(int(5 + (nomor / len(semua)) * 85), "Menulis teks per halaman")
        return

    isi = "\n\n".join(
        f"--- Halaman {nomor} ---\n\n{dasar.normalisasi_teks(teks) or '(tanpa teks)'}"
        for nomor, teks in enumerate(semua, start=1)
    )
    _tulis_berkas(konteks, f"{akar}-per-halaman.txt", isi)
    konteks.laporkan(96, f"Teks {len(semua)} halaman dipisahkan")


@daftarkan_layanan("ekstrak-gambar")
def ekstrak_gambar(konteks: KonteksPemrosesan) -> None:
    """
    Mengambil gambar yang tertanam di dalam dokumen.

    Parameter formulir:
        format: png atau jpg.
        ukuran_minimal: Ukuran minimum gambar dalam piksel.
        bungkus_zip: Membungkus hasil dalam ZIP.
    """
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    pembaca = dasar.buka_pdf(jalur)
    format_gambar = konteks.ambil_pilihan("format", "png")
    ukuran_minimal = max(0, konteks.ambil_bulat("ukuran_minimal", 64))

    jumlah = 0
    total_halaman = len(pembaca.pages)

    for indeks, halaman in enumerate(pembaca.pages):
        try:
            daftar_gambar = list(halaman.images)
        except Exception:  # noqa: BLE001
            continue

        for urutan, gambar_berkas in enumerate(daftar_gambar, start=1):
            try:
                citra = gambar_berkas.image
                if citra is None:
                    continue
                if max(citra.width, citra.height) < ukuran_minimal:
                    continue

                if citra.mode in {"RGBA", "LA", "P"} and format_gambar == "jpg":
                    from PIL import Image as Citra

                    latar = Citra.new("RGB", citra.size, (255, 255, 255))
                    rgba = citra.convert("RGBA")
                    latar.paste(rgba, mask=rgba.split()[-1])
                    citra = latar

                ekstensi = "jpg" if format_gambar == "jpg" else "png"
                nama = f"{akar}-hal{indeks + 1:03d}-gambar{urutan:02d}.{ekstensi}"
                tujuan = konteks.direktori_keluaran / nama

                penampung = dasar.gambar_ke_bytes(citra, ekstensi)
                tujuan.write_bytes(penampung.getvalue())

                tipe = "image/jpeg" if ekstensi == "jpg" else "image/png"
                konteks.tambah_keluaran(tujuan, nama=nama, tipe_mime=tipe)
                jumlah += 1
            except Exception:  # noqa: BLE001 - lewati gambar yang tidak dapat diekstrak
                continue

        konteks.laporkan(int(5 + (indeks / max(total_halaman, 1)) * 85), "Mengekstrak gambar")

    if jumlah == 0:
        raise GalatPemrosesan(
            "Tidak ada gambar yang memenuhi kriteria pada dokumen ini. "
            "Coba turunkan ukuran minimal gambar."
        )

    konteks.laporkan(96, f"{jumlah} gambar berhasil diekstrak")


@daftarkan_layanan("ekstrak-tabel")
def ekstrak_tabel(konteks: KonteksPemrosesan) -> None:
    """
    Mengenali tabel sederhana dan mengekspornya ke Excel atau CSV.

    Deteksi bekerja dengan mengelompokkan potongan teks berdasarkan
    koordinat vertikal, lalu memisahkan kolom berdasarkan jarak
    horizontal. Tabel tanpa garis dengan tata letak rumit dapat
    menghasilkan kolom yang kurang tepat.
    """
    from openpyxl import Workbook

    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    format_keluaran = konteks.ambil_pilihan("format", "xlsx")
    semua_teks = dasar.teks_seluruh_halaman(jalur)
    total = len(semua_teks)
    dipilih = dasar.parse_halaman(konteks.ambil_teks("halaman"), total)

    tabel_per_halaman: list[tuple[int, list[list[str]]]] = []

    for nomor in dipilih:
        baris = _baris_ke_kolom(semua_teks[nomor - 1])
        if not baris:
            # Teks biasa menghilangkan posisi kolom, sehingga posisi karakter
            # dipakai sebagai upaya kedua sebelum halaman dinyatakan tanpa tabel.
            baris = _baris_dari_posisi(jalur, nomor - 1)
        if baris:
            tabel_per_halaman.append((nomor, baris))
        konteks.laporkan(int(5 + (dipilih.index(nomor) / max(len(dipilih), 1)) * 80), "Mengenali tabel")

    if not tabel_per_halaman:
        raise GalatPemrosesan(
            "Tidak ada tabel yang dapat dikenali pada halaman yang dipilih. "
            "Gunakan alat Ekstrak Teks untuk mengambil isi dokumen."
        )

    if format_keluaran == "csv":
        tujuan = konteks.direktori_keluaran / f"{akar}-tabel.csv"
        with tujuan.open("w", encoding="utf-8", newline="") as berkas_csv:
            penulis = csv.writer(berkas_csv)
            for nomor, baris in tabel_per_halaman:
                penulis.writerow([f"Halaman {nomor}"])
                for satu_baris in baris:
                    penulis.writerow(satu_baris)
                penulis.writerow([])
        konteks.tambah_keluaran(tujuan, nama=tujuan.name, tipe_mime="text/csv")
    else:
        buku = Workbook()
        buku.remove(buku.active)

        for nomor, baris in tabel_per_halaman:
            lembar = buku.create_sheet(title=f"Halaman {nomor}")
            for satu_baris in baris:
                lembar.append(satu_baris)
            for kolom in lembar.columns:
                lebar = max((len(str(sel.value or "")) for sel in kolom), default=10)
                lembar.column_dimensions[kolom[0].column_letter].width = min(max(lebar + 2, 10), 60)

        tujuan = konteks.direktori_keluaran / f"{akar}-tabel.xlsx"
        buku.save(tujuan)
        konteks.tambah_keluaran(
            tujuan,
            nama=tujuan.name,
            tipe_mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    jumlah_baris = sum(len(baris) for _, baris in tabel_per_halaman)
    konteks.laporkan(96, f"{jumlah_baris} baris tabel dari {len(tabel_per_halaman)} halaman")


def _baris_dari_posisi(jalur, indeks: int) -> list[list[str]]:
    """
    Mengubah potongan teks berposisi menjadi baris dan kolom tabel.

    Potongan yang berada pada ketinggian sama digabung menjadi satu baris,
    lalu dipisahkan menjadi kolom berdasarkan jarak horizontal antar
    potongan. Cara ini membuat tabel tanpa garis tetap dapat dikenali.

    Parameter:
        jalur: Lokasi berkas PDF.
        indeks: Indeks halaman dimulai dari nol.

    Hasil:
        Daftar baris, setiap baris berisi daftar sel.
    """
    potongan = dasar.potongan_teks_halaman(jalur, indeks)
    if not potongan:
        return []

    # Kelompokkan potongan menjadi baris berdasarkan titik tengah vertikal.
    tinggi_rata = sum(butir["atas"] - butir["bawah"] for butir in potongan) / len(potongan)
    toleransi = max(2.0, tinggi_rata * 0.6)

    terurut = sorted(potongan, key=lambda butir: (-butir["atas"], butir["kiri"]))

    baris_mentah: list[list[dict]] = []
    for butir in terurut:
        tengah = (butir["atas"] + butir["bawah"]) / 2
        if baris_mentah:
            baris_terakhir = baris_mentah[-1]
            tengah_terakhir = sum((b["atas"] + b["bawah"]) / 2 for b in baris_terakhir) / len(
                baris_terakhir
            )
            if abs(tengah - tengah_terakhir) <= toleransi:
                baris_terakhir.append(butir)
                continue
        baris_mentah.append([butir])

    # Pisahkan setiap baris menjadi kolom berdasarkan jarak antar potongan.
    batas_kolom = max(6.0, tinggi_rata * 0.6)
    hasil: list[list[str]] = []

    for baris in baris_mentah:
        kolom: list[str] = []
        sebelumnya = None

        for butir in sorted(baris, key=lambda b: b["kiri"]):
            if sebelumnya is not None:
                jarak = butir["kiri"] - sebelumnya["kanan"]
                if jarak > batas_kolom * 2:
                    kolom.append(butir["teks"])
                    sebelumnya = butir
                    continue
                kolom[-1] = f"{kolom[-1]} {butir['teks']}".strip()
            else:
                kolom.append(butir["teks"])

            sebelumnya = butir

        if len(kolom) >= 2:
            hasil.append(kolom)

    return hasil


def _baris_ke_kolom(teks: str) -> list[list[str]]:
    """
    Mengubah teks halaman menjadi baris dan kolom tabel.

    Pemisahan kolom memakai pola pemisah yang umum: dua spasi atau lebih,
    karakter pipa, dan tab.
    """
    hasil: list[list[str]] = []

    for baris in (teks or "").splitlines():
        baris = baris.rstrip()
        if not baris.strip():
            continue

        if "|" in baris:
            kolom = [bagian.strip() for bagian in baris.split("|") if bagian.strip()]
        else:
            import re

            kolom = [bagian.strip() for bagian in re.split(r"\s{2,}|\t", baris) if bagian.strip()]

        if len(kolom) >= 2:
            hasil.append(kolom)

    return hasil


@daftarkan_layanan("ekstrak-lampiran")
def ekstrak_lampiran(konteks: KonteksPemrosesan) -> None:
    """Mengambil berkas yang tertanam sebagai lampiran PDF."""
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    pembaca = dasar.buka_pdf(jalur)

    try:
        lampiran = pembaca.attachments
    except Exception as galat:  # noqa: BLE001
        raise GalatPemrosesan("Lampiran dokumen tidak dapat dibaca.") from galat

    if not lampiran:
        raise GalatPemrosesan("Dokumen ini tidak memiliki lampiran tertanam.")

    jumlah = 0
    for nama, daftar_isi in lampiran.items():
        nama_aman = dasar.nama_berkas_aman(nama, f"lampiran-{jumlah + 1}")
        tujuan = konteks.direktori_keluaran / nama_aman
        isi = daftar_isi[0] if isinstance(daftar_isi, list) else daftar_isi
        tujuan.write_bytes(isi)
        konteks.tambah_keluaran(
            tujuan, nama=tujuan.name, tipe_mime="application/octet-stream"
        )
        jumlah += 1

    konteks.laporkan(96, f"{jumlah} lampiran berhasil diambil")


@daftarkan_layanan("pratinjau-halaman")
def pratinjau_halaman(konteks: KonteksPemrosesan) -> None:
    """
    Menghasilkan gambar pratinjau setiap halaman.

    Parameter formulir:
        dpi: Resolusi gambar pratinjau.
    """
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    dpi = max(48, min(200, konteks.ambil_bulat("dpi", 96)))
    total = dasar.jumlah_halaman(jalur)

    if total > 300:
        raise GalatPemrosesan(
            f"Dokumen memiliki {total} halaman. Pratinjau dibatasi 300 halaman per pekerjaan."
        )

    for indeks in range(total):
        gambar = dasar.render_halaman(jalur, indeks, dpi=dpi)
        nama = f"{akar}-pratinjau-{indeks + 1:03d}.png"
        tujuan = konteks.direktori_keluaran / nama
        tujuan.write_bytes(dasar.gambar_ke_bytes(gambar, "png").getvalue())
        konteks.tambah_keluaran(tujuan, nama=nama, tipe_mime="image/png")
        konteks.laporkan(int(5 + ((indeks + 1) / total) * 85), "Membuat pratinjau")

    konteks.laporkan(96, f"{total} pratinjau halaman dibuat")
