"""
Layanan tanda tangan dokumen.

Mendukung dua jenis tanda tangan:
    visual      Blok tanda tangan yang digambar pada halaman.
    sertifikat  Tanda tangan digital PAdES menggunakan sertifikat PKCS#12.

Perbedaan keduanya ditampilkan secara jelas kepada pengguna agar tidak
menimbulkan kesan keamanan yang berlebihan.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from django.utils import timezone

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.registri import daftarkan_layanan

POSISI_TANDA_TANGAN = {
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


def _gambar_blok_tanda_tangan(
    konteks: KonteksPemrosesan, jalur, nama_penanda: str, alasan: str
) -> Path:
    """
    Menggambar blok tanda tangan visual pada halaman.

    Parameter:
        konteks: Konteks pemrosesan.
        jalur: Lokasi berkas PDF.
        nama_penanda: Nama yang tercetak pada blok.
        alasan: Alasan penandatanganan.

    Hasil:
        Jalur berkas hasil.
    """
    from pypdf import PdfWriter

    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)
    dipilih = set(dasar.parse_halaman(konteks.ambil_teks("halaman"), total))
    posisi = konteks.ambil_pilihan("posisi", "kanan_bawah")
    lebar_kotak = max(60.0, konteks.ambil_angka("lebar", 180))
    tinggi_kotak = 76.0

    warna_utama = dasar.warna_rgb("#0F172A", (0.06, 0.09, 0.16))
    warna_aksen = dasar.warna_rgb("#3B82F6", (0.23, 0.51, 0.96))
    warna_redup = dasar.warna_rgb("#64748B", (0.39, 0.45, 0.55))
    tanggal = datetime.now().strftime("%d %B %Y")

    penulis = PdfWriter()

    for indeks, halaman in enumerate(pembaca.pages):
        lebar = float(halaman.mediabox.width)
        tinggi = float(halaman.mediabox.height)

        if (indeks + 1) not in dipilih:
            penulis.add_page(halaman)
            continue

        def gambar(lapisan, lebar_halaman=lebar, tinggi_halaman=tinggi):
            faktor_x, faktor_y = POSISI_TANDA_TANGAN.get(posisi, (1.0, 0.0))
            margin = 40.0

            x = margin if faktor_x == 0 else (
                (lebar_halaman - lebar_kotak) / 2 if faktor_x == 0.5
                else lebar_halaman - margin - lebar_kotak
            )
            y = margin if faktor_y == 0 else (
                (tinggi_halaman - tinggi_kotak) / 2 if faktor_y == 0.5
                else tinggi_halaman - margin - tinggi_kotak
            )

            lapisan.saveState()
            lapisan.setStrokeColor(warna_aksen)
            lapisan.setLineWidth(0.8)
            lapisan.setFillColor(dasar.warna_rgb("#F8FAFC", (0.97, 0.98, 0.99)))
            lapisan.roundRect(x, y, lebar_kotak, tinggi_kotak, 4, stroke=1, fill=1)

            lapisan.setFillColor(warna_redup)
            lapisan.setFont("Helvetica", 6.5)
            lapisan.drawString(x + 8, y + tinggi_kotak - 12, "DITANDATANGANI SECARA ELEKTRONIK")

            lapisan.setStrokeColor(dasar.warna_rgb("#CBD5E1", (0.79, 0.84, 0.89)))
            lapisan.setLineWidth(0.6)
            lapisan.line(x + 8, y + tinggi_kotak - 18, x + lebar_kotak - 8, y + tinggi_kotak - 18)

            lapisan.setFillColor(warna_utama)
            lapisan.setFont("Helvetica-Bold", 11)
            lapisan.drawString(x + 8, y + tinggi_kotak - 34, nama_penanda[:34] or "Penanda tangan")

            lapisan.setFont("Helvetica", 7.5)
            lapisan.setFillColor(warna_redup)
            lapisan.drawString(x + 8, y + tinggi_kotak - 46, tanggal)
            if alasan:
                lapisan.drawString(x + 8, y + tinggi_kotak - 57, f"Alasan: {alasan[:36]}")

            lapisan.setFillColor(warna_aksen)
            lapisan.setFont("Helvetica", 6)
            lapisan.drawString(x + 8, y + 8, "Dokuvia - tanda tangan visual")

            lapisan.restoreState()

        penulis.add_page(dasar.tempel_ke_salinan(halaman, lebar, tinggi, gambar))
        konteks.laporkan(int(10 + (indeks / total) * 80), "Menambahkan tanda tangan visual")

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    tujuan = konteks.direktori_keluaran / f"{akar}-bertanda-tangan.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    return tujuan


@daftarkan_layanan("tanda-tangan-pdf")
def tanda_tangan_pdf(konteks: KonteksPemrosesan) -> None:
    """
    Menandatangani dokumen secara visual atau dengan sertifikat digital.

    Parameter formulir:
        jenis: visual atau sertifikat.
        nama_penanda_tangan, alasan, halaman, posisi, lebar.
    """
    jalur = konteks.masukan()
    jenis = konteks.ambil_pilihan("jenis", "visual")
    nama_penanda = konteks.ambil_teks("nama_penanda_tangan") or _nama_pemilik(konteks)
    alasan = konteks.ambil_teks("alasan")

    if jenis == "visual":
        tujuan = _gambar_blok_tanda_tangan(konteks, jalur, nama_penanda, alasan)
        konteks.tambah_keluaran(
            tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan)
        )
        konteks.laporkan(
            96,
            "Tanda tangan visual ditambahkan. Tanda tangan ini tidak memiliki kekuatan "
            "kriptografis; gunakan mode sertifikat untuk keperluan itu.",
        )
        return

    _tanda_tangan_sertifikat(konteks, jalur, nama_penanda, alasan)


def _nama_pemilik(konteks: KonteksPemrosesan) -> str:
    """Mengambil nama pemilik pekerjaan untuk dipakai pada tanda tangan."""
    pengguna = konteks.pekerjaan.pengguna
    if pengguna:
        return pengguna.nama_tampilan
    return "Penanda tangan"


def _tanda_tangan_sertifikat(
    konteks: KonteksPemrosesan, jalur, nama_penanda: str, alasan: str
) -> None:
    """
    Menerapkan tanda tangan digital PAdES dengan sertifikat PKCS#12.

    Berkas sertifikat dan sandinya diambil dari berkas pendamping yang
    diunggah bersama dokumen. Sandi sertifikat hanya dipakai selama
    proses berlangsung dan tidak disimpan.
    """
    try:
        from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
        from pyhanko.sign import signers
    except ImportError as galat:
        raise GalatPemrosesan(
            "Pustaka penandatanganan digital belum terpasang pada server ini. "
            "Pasang paket pyhanko lalu jalankan ulang pemrosesan."
        ) from galat

    pendamping = [
        berkas
        for berkas in konteks.berkas_masukan[1:]
        if berkas.nama_asli.lower().endswith((".p12", ".pfx"))
    ]

    if not pendamping:
        raise GalatPemrosesan(
            "Unggah berkas sertifikat PKCS#12 (.p12 atau .pfx) beserta dokumen yang akan ditandatangani."
        )

    sandi_sertifikat = konteks.ambil_teks("sandi_sertifikat")
    if not sandi_sertifikat:
        raise GalatPemrosesan("Isi sandi sertifikat pada kolom yang tersedia.")

    jalur_sertifikat = pendamping[0].jalur_lengkap

    try:
        penanda = signers.SimpleSigner.load_pkcs12(
            pfx_file=str(jalur_sertifikat), passphrase=sandi_sertifikat.encode("utf-8")
        )
    except Exception as galat:  # noqa: BLE001
        raise GalatPemrosesan(
            "Sertifikat tidak dapat dibuka. Periksa kembali berkas dan sandi sertifikat."
        ) from galat

    if penanda is None:
        raise GalatPemrosesan("Sertifikat tidak memuat kunci privat yang diperlukan.")

    meta = signers.PdfSignatureMetadata(
        field_name="TandaTanganDokuvia",
        reason=alasan or "Penandatanganan dokumen",
        location="Dokuvia",
        name=nama_penanda,
    )

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    tujuan = konteks.direktori_keluaran / f"{akar}-tertanda-digital.pdf"

    try:
        with Path(jalur).open("rb") as sumber, tujuan.open("wb") as keluaran:
            penulis = IncrementalPdfFileWriter(sumber)
            signers.sign_pdf(penulis, meta, signer=penanda, output=keluaran)
    except Exception as galat:  # noqa: BLE001
        raise GalatPemrosesan(
            "Penandatanganan digital gagal. Pastikan sertifikat masih berlaku dan dokumen tidak rusak."
        ) from galat

    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))
    konteks.laporkan(96, "Dokumen berhasil ditandatangani secara digital dengan sertifikat")


@daftarkan_layanan("verifikasi-tanda-tangan")
def verifikasi_tanda_tangan(konteks: KonteksPemrosesan) -> None:
    """
    Memeriksa tanda tangan digital yang tertanam pada dokumen.

    Laporan mencakup jumlah tanda tangan, nama penanda tangan, waktu
    penandatanganan, keutuhan dokumen setelah penandatanganan, serta
    status kepercayaan sertifikat.
    """
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]

    laporan: dict = {
        "berkas": berkas.nama_asli,
        "sidik_sha256": dasar.hitung_sidik_berkas(jalur),
        "waktu_pemeriksaan": timezone.now().isoformat(),
        "tanda_tangan": [],
        "catatan": (
            "Pemeriksaan keutuhan dokumen dilakukan secara kriptografis. "
            "Status kepercayaan sertifikat bergantung pada daftar sertifikat tepercaya "
            "yang tersedia pada server."
        ),
    }

    try:
        from pyhanko.pdf_utils.reader import PdfFileReader
        from pyhanko.sign.validation import validate_pdf_signature
    except ImportError:
        raise GalatPemrosesan(
            "Pustaka verifikasi tanda tangan belum terpasang pada server ini."
        )

    try:
        sumber = Path(jalur).open("rb")
    except OSError as galat:
        raise GalatPemrosesan("Dokumen tidak dapat dibaca untuk pemeriksaan tanda tangan.") from galat

    # Berkas harus tetap terbuka selama pemeriksaan berlangsung. Objek tanda
    # tangan menyimpan rujukan ke aliran berkas, sehingga menutupnya lebih awal
    # membuat pemeriksaan keutuhan gagal dengan galat "seek of closed file".
    with sumber:
        try:
            pembaca = PdfFileReader(sumber, strict=False)
            daftar_tanda = list(pembaca.embedded_signatures)
        except Exception as galat:  # noqa: BLE001
            raise GalatPemrosesan(
                "Dokumen tidak dapat dibaca untuk pemeriksaan tanda tangan."
            ) from galat

        if not daftar_tanda:
            raise GalatPemrosesan(
                "Dokumen ini tidak memiliki tanda tangan digital. "
                "Gunakan alat Tanda Tangan Digital untuk menambahkannya."
            )

        for urutan, tanda in enumerate(daftar_tanda, start=1):
            butir = {
                "nomor": urutan,
                "nama_bidang": str(getattr(tanda, "field_name", "") or ""),
                "subfilter": str(getattr(tanda, "sig_object", {}).get("/SubFilter", "")),
                "keutuhan": "tidak diketahui",
                "terpercaya": False,
                "penanda_tangan": "",
                "waktu": "",
            }

            try:
                status = validate_pdf_signature(tanda)
                butir["keutuhan"] = (
                    "utuh" if status.intact else "berubah setelah ditandatangani"
                )
                butir["terpercaya"] = bool(getattr(status, "trusted", False))

                sertifikat = getattr(status, "signing_cert", None)
                if sertifikat is not None:
                    subjek = getattr(sertifikat, "subject", None)
                    if subjek is not None:
                        butir["penanda_tangan"] = str(
                            subjek.native.get("common_name") or subjek.human_friendly
                        )

                waktu = getattr(status, "signer_reported_dt", None)
                if waktu:
                    butir["waktu"] = waktu.isoformat()
            except Exception as galat:  # noqa: BLE001
                butir["keutuhan"] = f"gagal diperiksa: {type(galat).__name__}"

            laporan["tanda_tangan"].append(butir)

    laporan["jumlah_tanda_tangan"] = len(laporan["tanda_tangan"])

    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)
    tujuan = konteks.direktori_keluaran / f"{akar}-verifikasi-tanda-tangan.json"
    tujuan.write_text(json.dumps(laporan, ensure_ascii=False, indent=2), encoding="utf-8")
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, tipe_mime="application/json")

    utuh = sum(1 for butir in laporan["tanda_tangan"] if butir["keutuhan"] == "utuh")
    konteks.laporkan(
        96, f"{len(laporan['tanda_tangan'])} tanda tangan diperiksa, {utuh} dinyatakan utuh"
    )
