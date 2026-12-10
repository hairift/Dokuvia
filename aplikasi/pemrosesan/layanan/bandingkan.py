"""
Layanan perbandingan dua dokumen.

Menghasilkan laporan perbedaan teks antardokumen dalam format HTML,
teks biasa, atau PDF. Laporan memuat jumlah halaman yang berbeda,
baris yang ditambahkan, dan baris yang dihapus.
"""

from __future__ import annotations

import difflib
import html
from pathlib import Path

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.registri import daftarkan_layanan


def _baris_teks(jalur, abaikan_spasi: bool) -> list[str]:
    """
    Mengambil seluruh baris teks dokumen untuk dibandingkan.

    Parameter:
        jalur: Lokasi berkas PDF.
        abaikan_spasi: Menyeragamkan spasi sebelum perbandingan.

    Hasil:
        Daftar baris teks.
    """
    halaman = dasar.teks_seluruh_halaman(jalur)
    baris: list[str] = []

    for nomor, isi in enumerate(halaman, start=1):
        baris.append(f"[Halaman {nomor}]")
        for satu_baris in (isi or "").splitlines():
            bersih = " ".join(satu_baris.split()) if abaikan_spasi else satu_baris.rstrip()
            if bersih:
                baris.append(bersih)

    return baris


def _buat_laporan_teks(
    nama_a: str, nama_b: str, operasi: list[str], statistik: dict
) -> str:
    """Menyusun laporan perbandingan dalam bentuk teks biasa."""
    bagian = [
        "LAPORAN PERBANDINGAN DOKUMEN",
        "=" * 52,
        f"Dokumen A : {nama_a}",
        f"Dokumen B : {nama_b}",
        "",
        f"Baris ditambahkan : {statistik['ditambah']}",
        f"Baris dihapus     : {statistik['dihapus']}",
        f"Baris berubah     : {statistik['diubah']}",
        f"Tingkat kemiripan : {statistik['kemiripan']}%",
        "",
        "RINCIAN PERBEDAAN",
        "-" * 52,
    ]
    bagian.extend(operasi)
    return "\n".join(bagian)


def _buat_laporan_html(
    nama_a: str, nama_b: str, operasi: list[str], statistik: dict
) -> str:
    """Menyusun laporan perbandingan dalam bentuk HTML mandiri."""
    potongan: list[str] = []

    for baris in operasi:
        if baris.startswith("+++") or baris.startswith("---") or baris.startswith("@@"):
            continue
        kelas = "sama"
        if baris.startswith("+"):
            kelas = "tambah"
        elif baris.startswith("-"):
            kelas = "hapus"
        potongan.append(
            f'<div class="baris {kelas}">{html.escape(baris)}</div>'
        )

    return f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<title>Perbandingan {html.escape(nama_a)} dan {html.escape(nama_b)}</title>
<style>
:root{{--biru:#3B82F6;--ungu:#8B5CF6;--gelap:#0F172A;--redup:#64748B}}
*{{box-sizing:border-box}}
body{{font-family:ui-sans-serif,system-ui,'Segoe UI',sans-serif;margin:0;background:#F8FAFC;color:var(--gelap)}}
.wadah{{max-width:1080px;margin:0 auto;padding:48px 24px 80px}}
h1{{font-size:1.65rem;letter-spacing:-.02em;margin:0 0 6px}}
.sub{{color:var(--redup);font-size:.9rem;margin-bottom:28px}}
.kartu{{background:#fff;border:1px solid #E2E8F0;border-radius:14px;padding:22px;margin-bottom:24px}}
.statistik{{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:14px}}
.angka{{font-size:1.6rem;font-weight:600;letter-spacing:-.02em}}
.label{{font-size:.75rem;color:var(--redup);text-transform:uppercase;letter-spacing:.06em}}
.tambah .angka{{color:#DC2626}}
.hapus-angka .angka{{color:#16A34A}}
.diff{{background:#fff;border:1px solid #E2E8F0;border-radius:14px;overflow:hidden}}
.baris{{font-family:ui-monospace,'SFMono-Regular',Menlo,monospace;font-size:.82rem;
padding:3px 16px;white-space:pre-wrap;word-break:break-word;border-left:3px solid transparent}}
.baris.tambah{{background:#FEF2F2;border-left-color:#DC2626;color:#7F1D1D}}
.baris.hapus{{background:#F0FDF4;border-left-color:#16A34A;color:#14532D}}
.baris.sama{{color:#475569}}
.kosong{{padding:32px;text-align:center;color:var(--redup)}}
</style>
</head>
<body>
<div class="wadah">
<h1>Laporan Perbandingan Dokumen</h1>
<p class="sub">Dokumen A: {html.escape(nama_a)} &nbsp;|&nbsp; Dokumen B: {html.escape(nama_b)}</p>
<div class="kartu">
<div class="statistik">
<div><div class="label">Ditambahkan</div><div class="angka tambah">{statistik['ditambah']}</div></div>
<div><div class="label">Dihapus</div><div class="angka hapus-angka">{statistik['dihapus']}</div></div>
<div><div class="label">Berubah</div><div class="angka">{statistik['diubah']}</div></div>
<div><div class="label">Kemiripan</div><div class="angka">{statistik['kemiripan']}%</div></div>
</div>
</div>
<div class="diff">
{''.join(potongan) if potongan else '<div class="kosong">Tidak ada perbedaan teks yang terdeteksi.</div>'}
</div>
</div>
</body>
</html>"""


@daftarkan_layanan("bandingkan-pdf")
def bandingkan_pdf(konteks: KonteksPemrosesan) -> None:
    """
    Membandingkan dua dokumen dan menghasilkan laporan perbedaan.

    Parameter formulir:
        format_laporan: html, teks, atau pdf.
        abaikan_spasi: Mengabaikan perbedaan spasi.
    """
    if len(konteks.berkas_masukan) < 2:
        raise GalatPemrosesan("Perbandingan membutuhkan dua dokumen PDF.")

    jalur_a = konteks.masukan(0)
    jalur_b = konteks.masukan(1)
    nama_a = konteks.nama_masukan[0]
    nama_b = konteks.nama_masukan[1]

    abaikan_spasi = konteks.ambil_boolean("abaikan_spasi", True)
    format_laporan = konteks.ambil_pilihan("format_laporan", "html")

    konteks.laporkan(10, "Membaca dokumen pertama")
    baris_a = _baris_teks(jalur_a, abaikan_spasi)

    konteks.laporkan(35, "Membaca dokumen kedua")
    baris_b = _baris_teks(jalur_b, abaikan_spasi)

    konteks.laporkan(60, "Menghitung perbedaan")

    pembanding = difflib.SequenceMatcher(None, baris_a, baris_b)
    operasi = list(
        difflib.unified_diff(baris_a, baris_b, fromfile=nama_a, tofile=nama_b, lineterm="", n=2)
    )

    ditambah = sum(1 for baris in operasi if baris.startswith("+") and not baris.startswith("+++"))
    dihapus = sum(1 for baris in operasi if baris.startswith("-") and not baris.startswith("---"))
    diubah = sum(
        1
        for blok in pembanding.get_opcodes()
        if blok[0] == "replace"
    )
    kemiripan = round(pembanding.ratio() * 100, 1)

    statistik = {
        "ditambah": ditambah,
        "dihapus": dihapus,
        "diubah": diubah,
        "kemiripan": kemiripan,
    }

    akar_a, _ = dasar.pecah_nama_berkas(nama_a)
    akar_b, _ = dasar.pecah_nama_berkas(nama_b)

    if format_laporan == "teks":
        isi = _buat_laporan_teks(nama_a, nama_b, operasi, statistik)
        tujuan = konteks.direktori_keluaran / f"perbandingan-{akar_a}-{akar_b}.txt"
        tujuan.write_text(isi, encoding="utf-8")
        konteks.tambah_keluaran(tujuan, nama=tujuan.name, tipe_mime="text/plain")

    elif format_laporan == "pdf":
        isi_html = _buat_laporan_html(nama_a, nama_b, operasi, statistik)
        tujuan_html = konteks.direktori_keluaran / "laporan-sementara.html"
        tujuan_html.write_text(isi_html, encoding="utf-8")

        from aplikasi.pemrosesan.layanan.konversi_masuk import html_ke_pdf

        tujuan_pdf = konteks.direktori_keluaran / f"perbandingan-{akar_a}-{akar_b}.pdf"
        html_ke_pdf(tujuan_html, tujuan_pdf, ukuran="a4", orientasi="potret", margin=36)
        konteks.tambah_keluaran(
            tujuan_pdf, nama=tujuan_pdf.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan_pdf)
        )

    else:
        isi = _buat_laporan_html(nama_a, nama_b, operasi, statistik)
        tujuan = konteks.direktori_keluaran / f"perbandingan-{akar_a}-{akar_b}.html"
        tujuan.write_text(isi, encoding="utf-8")
        konteks.tambah_keluaran(tujuan, nama=tujuan.name, tipe_mime="text/html")

    konteks.laporkan(
        96,
        f"Kemiripan {kemiripan}% dengan {ditambah} baris ditambahkan dan {dihapus} baris dihapus",
    )
