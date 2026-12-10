"""
Fungsi dasar pemrosesan dokumen.

Modul ini menyatukan operasi tingkat rendah yang dipakai ulang oleh
banyak layanan alat: membuka PDF, membaca rentang halaman, merender
halaman menjadi gambar, membuat lapisan overlay, dan memverifikasi
berkas hasil.
"""

from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Callable, Iterable, Sequence

import pypdfium2 as pdfium
from PIL import Image, ImageOps
from pypdf import PageObject, PdfReader, PdfWriter
from reportlab.lib.colors import Color
from reportlab.pdfgen import canvas as kanvas_reportlab

from aplikasi.pemrosesan.konteks import GalatPemrosesan

# ---------------------------------------------------------------------------
# Konstanta ukuran kertas dalam poin (1 inci = 72 poin)
# ---------------------------------------------------------------------------

UKURAN_KERTAS: dict[str, tuple[float, float]] = {
    "a3": (841.89, 1190.55),
    "a4": (595.28, 841.89),
    "a5": (419.53, 595.28),
    "letter": (612.0, 792.0),
    "legal": (612.0, 1008.0),
}

NAMA_UKURAN = {
    "a3": "A3",
    "a4": "A4",
    "a5": "A5",
    "letter": "Letter",
    "legal": "Legal",
}

# Batas aman agar satu pekerjaan tidak menghabiskan memori server.
BATAS_HALAMAN_RENDER = 800


# ---------------------------------------------------------------------------
# Membuka dan menyimpan PDF
# ---------------------------------------------------------------------------


def buka_pdf(jalur: Path | str, izinkan_terkunci: bool = False) -> PdfReader:
    """
    Membuka berkas PDF dan mengembalikan pembaca pypdf.

    Parameter:
        jalur: Lokasi berkas PDF.
        izinkan_terkunci: Bila benar, berkas terenkripsi tetap dikembalikan
            agar layanan dapat memeriksa statusnya.

    Hasil:
        Objek PdfReader yang siap dipakai.

    Galat:
        GalatPemrosesan bila berkas tidak dapat dibaca atau terkunci.
    """
    jalur = Path(jalur)

    if not jalur.is_file():
        raise GalatPemrosesan("Berkas PDF tidak ditemukan.")

    try:
        pembaca = PdfReader(str(jalur), strict=False)
    except Exception as galat:  # noqa: BLE001 - pesan diseragamkan untuk pengguna
        raise GalatPemrosesan(
            "Berkas tidak dapat dibaca sebagai PDF. Berkas mungkin rusak atau bukan PDF asli."
        ) from galat

    if pembaca.is_encrypted and not izinkan_terkunci:
        raise GalatPemrosesan(
            "Dokumen terkunci dengan sandi. Gunakan alat Buka Kunci PDF terlebih dahulu."
        )

    if not izinkan_terkunci and len(pembaca.pages) == 0:
        raise GalatPemrosesan("Dokumen tidak memiliki halaman yang dapat diproses.")

    return pembaca


def buka_pdf_terbuka(jalur: Path | str, sandi: str = "") -> PdfReader:
    """
    Membuka PDF terenkripsi dengan sandi yang diberikan.

    Parameter:
        jalur: Lokasi berkas PDF.
        sandi: Sandi dokumen.

    Hasil:
        PdfReader yang sudah didekripsi.
    """
    pembaca = buka_pdf(jalur, izinkan_terkunci=True)

    if pembaca.is_encrypted:
        try:
            berhasil = pembaca.decrypt(sandi)
        except Exception as galat:  # noqa: BLE001
            raise GalatPemrosesan("Sandi dokumen tidak dapat diproses.") from galat

        if not berhasil:
            raise GalatPemrosesan("Sandi dokumen salah. Periksa kembali lalu coba lagi.")

    if len(pembaca.pages) == 0:
        raise GalatPemrosesan("Dokumen tidak memiliki halaman yang dapat diproses.")

    return pembaca


def simpan_pdf(penulis: PdfWriter, jalur: Path | str) -> Path:
    """
    Menyimpan penulis PDF ke jalur tujuan.

    Parameter:
        penulis: Objek PdfWriter yang sudah berisi halaman.
        jalur: Lokasi berkas tujuan.

    Hasil:
        Jalur berkas yang sudah disimpan.
    """
    jalur = Path(jalur)
    jalur.parent.mkdir(parents=True, exist_ok=True)

    if len(penulis.pages) == 0:
        raise GalatPemrosesan("Tidak ada halaman yang dapat disimpan pada dokumen hasil.")

    try:
        with jalur.open("wb") as berkas:
            penulis.write(berkas)
    except Exception as galat:  # noqa: BLE001
        raise GalatPemrosesan("Dokumen hasil gagal disimpan.") from galat

    return jalur


def jumlah_halaman(jalur: Path | str) -> int:
    """Menghitung jumlah halaman sebuah PDF tanpa memuat seluruh isi."""
    return len(buka_pdf(jalur).pages)


def verifikasi_pdf(jalur: Path | str) -> int:
    """
    Memverifikasi bahwa berkas hasil benar-benar dapat dibuka sebagai PDF.

    Parameter:
        jalur: Lokasi berkas yang akan diperiksa.

    Hasil:
        Jumlah halaman dokumen hasil.

    Galat:
        GalatPemrosesan bila berkas hasil tidak valid.
    """
    jalur = Path(jalur)

    if not jalur.is_file() or jalur.stat().st_size < 32:
        raise GalatPemrosesan("Berkas hasil tidak terbentuk dengan benar.")

    try:
        with jalur.open("rb") as berkas:
            if berkas.read(5) != b"%PDF-":
                raise GalatPemrosesan("Berkas hasil bukan PDF yang valid.")
        pembaca = PdfReader(str(jalur), strict=False)

        # Dokumen terenkripsi tidak dapat dihitung halamannya tanpa sandi,
        # namun tetap dianggap valid karena strukturnya berhasil dibaca.
        if pembaca.is_encrypted:
            return 0

        total = len(pembaca.pages)
    except GalatPemrosesan:
        raise
    except Exception as galat:  # noqa: BLE001
        raise GalatPemrosesan("Berkas hasil tidak dapat dibuka kembali sebagai PDF.") from galat

    if total == 0:
        raise GalatPemrosesan("Berkas hasil tidak memiliki halaman.")

    return total


# ---------------------------------------------------------------------------
# Rentang halaman
# ---------------------------------------------------------------------------


def parse_halaman(spesifikasi: str | None, total: int) -> list[int]:
    """
    Mengubah teks rentang halaman menjadi daftar nomor halaman.

    Format yang didukung:
        "1-3,5"        halaman 1 sampai 3 dan halaman 5
        "semua"        seluruh halaman
        "ganjil"       halaman ganjil
        "genap"        halaman genap
        "-1"           halaman terakhir
        "2-"           halaman 2 sampai akhir

    Parameter:
        spesifikasi: Teks rentang dari pengguna.
        total: Jumlah halaman dokumen.

    Hasil:
        Daftar nomor halaman berurutan tanpa duplikat, dimulai dari 1.
    """
    if total <= 0:
        return []

    teks = (spesifikasi or "").strip().lower()

    if teks in {"", "semua", "all", "*"}:
        return list(range(1, total + 1))

    if teks in {"ganjil", "odd"}:
        return [nomor for nomor in range(1, total + 1) if nomor % 2 == 1]

    if teks in {"genap", "even"}:
        return [nomor for nomor in range(1, total + 1) if nomor % 2 == 0]

    hasil: list[int] = []

    for potongan in re.split(r"[,;\s]+", teks):
        potongan = potongan.strip()
        if not potongan:
            continue

        if "-" in potongan[1:]:
            awal_teks, _, akhir_teks = potongan.partition("-")
            awal = _ke_nomor(awal_teks, total, bawaan=1)
            akhir = _ke_nomor(akhir_teks, total, bawaan=total)
            if awal > akhir:
                awal, akhir = akhir, awal
            hasil.extend(range(awal, akhir + 1))
        else:
            hasil.append(_ke_nomor(potongan, total, bawaan=1))

    # Buang nilai di luar jangkauan dan pertahankan urutan kemunculan.
    bersih: list[int] = []
    for nomor in hasil:
        if 1 <= nomor <= total and nomor not in bersih:
            bersih.append(nomor)

    if not bersih:
        raise GalatPemrosesan(
            f"Rentang halaman tidak valid. Dokumen ini memiliki {total} halaman."
        )

    return bersih


def _ke_nomor(potongan: str, total: int, bawaan: int) -> int:
    """Mengubah satu potongan teks menjadi nomor halaman."""
    potongan = potongan.strip()
    if potongan == "":
        return bawaan

    try:
        nomor = int(potongan)
    except ValueError as galat:
        raise GalatPemrosesan(
            f"Nomor halaman '{potongan}' tidak dikenali. Gunakan angka, misalnya 1-3,5."
        ) from galat

    # Nilai negatif dihitung dari halaman terakhir.
    if nomor < 0:
        nomor = total + nomor + 1

    return nomor


def parse_urutan(spesifikasi: str, total: int) -> list[int]:
    """
    Mengubah pola urutan halaman menjadi daftar nomor halaman.

    Berbeda dengan parse_halaman, fungsi ini mempertahankan pengulangan
    sehingga pola "1,2,2,3" menghasilkan empat halaman.

    Parameter:
        spesifikasi: Pola urutan, misalnya "3,1,2".
        total: Jumlah halaman dokumen.

    Hasil:
        Daftar nomor halaman sesuai pola.
    """
    teks = (spesifikasi or "").strip()
    if not teks:
        return list(range(1, total + 1))

    hasil: list[int] = []

    for potongan in re.split(r"[,;\s]+", teks):
        potongan = potongan.strip()
        if not potongan:
            continue

        if "-" in potongan[1:]:
            awal_teks, _, akhir_teks = potongan.partition("-")
            awal = _ke_nomor(awal_teks, total, bawaan=1)
            akhir = _ke_nomor(akhir_teks, total, bawaan=total)
            langkah = 1 if akhir >= awal else -1
            hasil.extend(range(awal, akhir + langkah, langkah))
        else:
            hasil.append(_ke_nomor(potongan, total, bawaan=1))

    for nomor in hasil:
        if not 1 <= nomor <= total:
            raise GalatPemrosesan(
                f"Halaman {nomor} berada di luar jangkauan. Dokumen memiliki {total} halaman."
            )

    if not hasil:
        raise GalatPemrosesan("Pola urutan halaman tidak menghasilkan satu halaman pun.")

    return hasil


# ---------------------------------------------------------------------------
# Ukuran, warna, dan gambar
# ---------------------------------------------------------------------------


def ukuran_kertas(nama: str, orientasi: str = "potret") -> tuple[float, float]:
    """
    Mengembalikan ukuran kertas dalam poin.

    Parameter:
        nama: Kunci ukuran kertas, misalnya "a4".
        orientasi: "potret" atau "lanskap".

    Hasil:
        Pasangan lebar dan tinggi dalam poin.
    """
    lebar, tinggi = UKURAN_KERTAS.get((nama or "a4").lower(), UKURAN_KERTAS["a4"])
    if (orientasi or "").lower() in {"lanskap", "landscape", "horizontal"}:
        return max(lebar, tinggi), min(lebar, tinggi)
    return min(lebar, tinggi), max(lebar, tinggi)


def warna_rgb(teks_warna: str | None, bawaan: tuple[float, float, float] = (0.0, 0.0, 0.0)):
    """
    Mengubah kode warna heksadesimal menjadi objek warna ReportLab.

    Parameter:
        teks_warna: Kode warna, misalnya "#3B82F6".
        bawaan: Warna cadangan bila kode tidak valid.

    Hasil:
        Objek Color ReportLab.
    """
    kode = (teks_warna or "").strip().lstrip("#")

    if len(kode) == 3:
        kode = "".join(karakter * 2 for karakter in kode)

    if len(kode) != 6:
        return Color(*bawaan)

    try:
        merah = int(kode[0:2], 16) / 255
        hijau = int(kode[2:4], 16) / 255
        biru = int(kode[4:6], 16) / 255
    except ValueError:
        return Color(*bawaan)

    return Color(merah, hijau, biru)


def buka_gambar(jalur: Path | str) -> Image.Image:
    """
    Membuka berkas gambar dan menormalkan orientasi serta mode warna.

    Parameter:
        jalur: Lokasi berkas gambar.

    Hasil:
        Objek gambar Pillow dalam mode RGB.
    """
    try:
        gambar = Image.open(str(jalur))
        gambar = ImageOps.exif_transpose(gambar)
        if gambar.mode not in {"RGB", "L"}:
            gambar = gambar.convert("RGB")
        elif gambar.mode == "L":
            gambar = gambar.convert("RGB")
        return gambar
    except Exception as galat:  # noqa: BLE001
        raise GalatPemrosesan("Gambar tidak dapat dibaca. Pastikan formatnya didukung.") from galat


def render_halaman(jalur: Path | str, indeks: int, dpi: int = 120) -> Image.Image:
    """
    Merender satu halaman PDF menjadi gambar.

    Parameter:
        jalur: Lokasi berkas PDF.
        indeks: Indeks halaman dimulai dari nol.
        dpi: Resolusi hasil render.

    Hasil:
        Gambar halaman dalam mode RGB.
    """
    dpi = max(36, min(int(dpi or 120), 600))

    dokumen = pdfium.PdfDocument(str(jalur))
    try:
        if indeks < 0 or indeks >= len(dokumen):
            raise GalatPemrosesan("Halaman yang diminta berada di luar jangkauan dokumen.")
        halaman = dokumen[indeks]
        try:
            bitmaps = halaman.render(scale=dpi / 72)
            gambar = bitmaps.to_pil()
            if gambar.mode != "RGB":
                gambar = gambar.convert("RGB")
            return gambar
        finally:
            halaman.close()
    finally:
        dokumen.close()


def render_semua_halaman(jalur: Path | str, dpi: int = 120) -> list[Image.Image]:
    """
    Merender seluruh halaman PDF menjadi daftar gambar.

    Parameter:
        jalur: Lokasi berkas PDF.
        dpi: Resolusi hasil render.

    Hasil:
        Daftar gambar sesuai urutan halaman.
    """
    dpi = max(36, min(int(dpi or 120), 400))
    dokumen = pdfium.PdfDocument(str(jalur))
    hasil: list[Image.Image] = []

    try:
        total = len(dokumen)
        if total > BATAS_HALAMAN_RENDER:
            raise GalatPemrosesan(
                f"Dokumen memiliki {total} halaman, melebihi batas render {BATAS_HALAMAN_RENDER} halaman."
            )

        for indeks in range(total):
            halaman = dokumen[indeks]
            try:
                bitmaps = halaman.render(scale=dpi / 72)
                gambar = bitmaps.to_pil()
                hasil.append(gambar.convert("RGB") if gambar.mode != "RGB" else gambar)
            finally:
                halaman.close()
    finally:
        dokumen.close()

    return hasil


def ukuran_halaman_poin(jalur: Path | str, indeks: int = 0) -> tuple[float, float]:
    """Mengembalikan ukuran halaman dalam poin berdasarkan indeks."""
    pembaca = buka_pdf(jalur)
    halaman = pembaca.pages[indeks]
    kotak = halaman.mediabox
    return float(kotak.width), float(kotak.height)


# ---------------------------------------------------------------------------
# Lapisan overlay
# ---------------------------------------------------------------------------


def buat_overlay(
    lebar: float,
    tinggi: float,
    penggambar: Callable[[kanvas_reportlab.Canvas, float, float], None],
) -> PageObject:
    """
    Membuat satu halaman overlay berisi gambar vektor.

    Parameter:
        lebar: Lebar halaman dalam poin.
        tinggi: Tinggi halaman dalam poin.
        penggambar: Callback yang menerima kanvas, lebar, dan tinggi.

    Hasil:
        Halaman pypdf yang siap ditempelkan ke halaman asli.
    """
    penampung = io.BytesIO()
    lapisan = kanvas_reportlab.Canvas(penampung, pagesize=(lebar, tinggi))

    # Simpan status agar transformasi tidak bocor ke elemen berikutnya.
    lapisan.saveState()
    penggambar(lapisan, lebar, tinggi)
    lapisan.restoreState()
    lapisan.showPage()
    lapisan.save()

    penampung.seek(0)
    return PdfReader(penampung).pages[0]


def tempel_overlay(halaman: PageObject, overlay: PageObject) -> None:
    """Menempelkan halaman overlay ke halaman tujuan."""
    halaman.merge_page(overlay)


def tempel_ke_salinan(
    sumber: PageObject, lebar: float, tinggi: float, penggambar: Callable
) -> PageObject:
    """
    Menempelkan overlay ke salinan halaman.

    Parameter:
        sumber: Halaman asli.
        lebar: Lebar halaman.
        tinggi: Tinggi halaman.
        penggambar: Callback penggambar overlay.

    Hasil:
        Halaman baru yang sudah memiliki overlay.
    """
    overlay = buat_overlay(lebar, tinggi, penggambar)
    halaman_baru = PageObject.create_blank_page(width=lebar, height=tinggi)
    halaman_baru.merge_page(sumber)
    halaman_baru.merge_page(overlay)
    return halaman_baru


# ---------------------------------------------------------------------------
# Pencarian teks dan koordinat
# ---------------------------------------------------------------------------


def buka_dokumen_pdfium(jalur: Path | str):
    """Membuka dokumen dengan pdfium untuk keperluan render dan pencarian teks."""
    try:
        return pdfium.PdfDocument(str(jalur))
    except Exception as galat:  # noqa: BLE001
        raise GalatPemrosesan("Dokumen tidak dapat dibuka untuk pratinjau.") from galat


def teks_halaman(jalur: Path | str, indeks: int) -> str:
    """
    Mengambil teks satu halaman berdasarkan indeks.

    Parameter:
        jalur: Lokasi berkas PDF.
        indeks: Indeks halaman dimulai dari nol.

    Hasil:
        Teks halaman, atau string kosong bila halaman tidak memiliki lapisan teks.
    """
    pembaca = buka_pdf(jalur)
    if indeks < 0 or indeks >= len(pembaca.pages):
        return ""
    try:
        return pembaca.pages[indeks].extract_text() or ""
    except Exception:  # noqa: BLE001
        return ""


def teks_seluruh_halaman(jalur: Path | str) -> list[str]:
    """
    Mengambil teks setiap halaman dokumen.

    Parameter:
        jalur: Lokasi berkas PDF.

    Hasil:
        Daftar teks per halaman.
    """
    pembaca = buka_pdf(jalur)
    hasil: list[str] = []

    for halaman in pembaca.pages:
        try:
            hasil.append(halaman.extract_text() or "")
        except Exception:  # noqa: BLE001
            hasil.append("")

    return hasil


def potongan_teks_halaman(jalur: Path | str, indeks: int) -> list[dict]:
    """
    Mengambil potongan teks satu halaman beserta kotak pembatasnya.

    Potongan dibentuk dengan menggabungkan karakter yang berdekatan. Jarak
    horizontal yang lebar dianggap sebagai batas kolom, sedangkan jarak
    vertikal dianggap sebagai batas baris. Data ini dipakai oleh alat
    pengenalan tabel karena ekstraksi teks biasa menghilangkan posisi kolom.

    Parameter:
        jalur: Lokasi berkas PDF.
        indeks: Indeks halaman dimulai dari nol.

    Hasil:
        Daftar kamus berisi kunci teks, kiri, bawah, kanan, dan atas.
    """
    try:
        dokumen = pdfium.PdfDocument(str(jalur))
    except Exception:  # noqa: BLE001
        return []

    try:
        halaman = dokumen[indeks]
        teks_halaman_pdfium = halaman.get_textpage()
        jumlah_karakter = teks_halaman_pdfium.count_chars()

        karakter: list[dict] = []
        for posisi in range(jumlah_karakter):
            try:
                kode = teks_halaman_pdfium.get_text_range(posisi, 1)
                kotak = teks_halaman_pdfium.get_charbox(posisi)
            except Exception:  # noqa: BLE001
                continue

            if not kode:
                continue

            kiri, bawah, kanan, atas = (float(nilai) for nilai in kotak)

            # Karakter spasi tetap dicatat sebagai penanda agar jarak antarkata
            # di dalam satu sel tidak hilang saat potongan digabungkan.
            karakter.append(
                {
                    "teks": " " if kode.isspace() else kode,
                    "kiri": kiri,
                    "bawah": bawah,
                    "kanan": kanan,
                    "atas": atas,
                    "spasi": bool(kode.isspace()),
                }
            )

        if not karakter:
            return []

        karakter_terlihat = [butir for butir in karakter if not butir["spasi"]]
        if not karakter_terlihat:
            return []

        tinggi_rata = sum(
            butir["atas"] - butir["bawah"] for butir in karakter_terlihat
        ) / len(karakter_terlihat)
        batas_kolom = max(6.0, tinggi_rata * 0.6)

        potongan: list[dict] = []
        sekarang = dict(karakter[0])

        for butir in karakter[1:]:
            jarak = butir["kiri"] - sekarang["kanan"]
            sebaris = abs(butir["bawah"] - sekarang["bawah"]) <= max(2.0, tinggi_rata * 0.5)

            if jarak <= batas_kolom and sebaris:
                sekarang["teks"] += butir["teks"]
                sekarang["kanan"] = max(sekarang["kanan"], butir["kanan"])
                sekarang["bawah"] = min(sekarang["bawah"], butir["bawah"])
                sekarang["atas"] = max(sekarang["atas"], butir["atas"])
            else:
                potongan.append(sekarang)
                sekarang = dict(butir)

        potongan.append(sekarang)

        for butir in potongan:
            butir["teks"] = " ".join(butir["teks"].split())

        return [butir for butir in potongan if butir["teks"]]
    finally:
        try:
            dokumen.close()
        except Exception:  # noqa: BLE001
            pass


def cari_kotak_teks(
    jalur: Path | str, indeks: int, frasa: str, batas: int = 400
) -> list[tuple[float, float, float, float]]:
    """
    Mencari kotak pembatas setiap kemunculan frasa pada satu halaman.

    Koordinat dikembalikan dalam satuan poin dengan titik asal di kiri bawah,
    sesuai konvensi PDF.

    Parameter:
        jalur: Lokasi berkas PDF.
        indeks: Indeks halaman dimulai dari nol.
        frasa: Teks yang dicari.
        batas: Jumlah kemunculan maksimum yang diproses.

    Hasil:
        Daftar kotak (kiri, bawah, kanan, atas).
    """
    frasa = (frasa or "").strip()
    if not frasa:
        return []

    dokumen = pdfium.PdfDocument(str(jalur))
    hasil: list[tuple[float, float, float, float]] = []

    try:
        if indeks < 0 or indeks >= len(dokumen):
            return []

        halaman = dokumen[indeks]
        try:
            halaman_teks = halaman.get_textpage()
            pencari = halaman_teks.search(frasa, match_case=False, match_whole_word=False)
            try:
                jumlah = 0
                while jumlah < batas:
                    temuan = pencari.get_next()
                    if not temuan:
                        break
                    posisi, panjang = temuan
                    hasil.extend(_gabung_kotak_karakter(halaman_teks, posisi, panjang))
                    jumlah += 1
            finally:
                pencari.close()
                halaman_teks.close()
        finally:
            halaman.close()
    finally:
        dokumen.close()

    return hasil


def _gabung_kotak_karakter(
    halaman_teks, posisi: int, panjang: int
) -> list[tuple[float, float, float, float]]:
    """
    Menggabungkan kotak karakter menjadi kotak per baris.

    Parameter:
        halaman_teks: Objek PdfTextPage.
        posisi: Indeks karakter awal.
        panjang: Jumlah karakter pada temuan.

    Hasil:
        Daftar kotak pembatas, satu kotak untuk setiap baris yang terdeteksi.
    """
    per_baris: dict[int, list[tuple[float, float, float, float]]] = {}

    for indeks_karakter in range(posisi, posisi + panjang):
        try:
            kiri, bawah, kanan, atas = halaman_teks.get_charbox(indeks_karakter)
        except Exception:  # noqa: BLE001
            continue
        if kanan <= kiri or atas <= bawah:
            continue
        # Kelompokkan karakter berdasarkan garis dasar yang dibulatkan.
        kunci = int(round(bawah / 2))
        per_baris.setdefault(kunci, []).append((kiri, bawah, kanan, atas))

    hasil: list[tuple[float, float, float, float]] = []
    for kotak_baris in per_baris.values():
        hasil.append(
            (
                min(kotak[0] for kotak in kotak_baris),
                min(kotak[1] for kotak in kotak_baris),
                max(kotak[2] for kotak in kotak_baris),
                max(kotak[3] for kotak in kotak_baris),
            )
        )

    return hasil


def normalisasi_teks(teks: str) -> str:
    """
    Merapikan teks hasil ekstraksi.

    Menghapus spasi berlebih, menyatukan pemenggalan baris yang tidak wajar,
    dan membuang karakter kendali yang tidak tercetak.
    """
    if not teks:
        return ""

    teks = teks.replace("\r\n", "\n").replace("\r", "\n")
    teks = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", teks)
    teks = re.sub(r"[ \t]+", " ", teks)
    teks = re.sub(r"\n{3,}", "\n\n", teks)

    return teks.strip()


def ringkas_teks(teks: str, batas: int = 180) -> str:
    """Memotong teks panjang menjadi ringkasan satu baris."""
    teks = re.sub(r"\s+", " ", teks or "").strip()
    if len(teks) <= batas:
        return teks
    return teks[: batas - 1].rstrip() + "…"


def judul_dari_nama_berkas(nama: str) -> str:
    """Menghasilkan judul dokumen yang rapi dari nama berkas."""
    dasar = Path(nama).stem
    dasar = re.sub(r"[_\-]+", " ", dasar).strip()
    return dasar[:1].upper() + dasar[1:] if dasar else "Dokumen"


def gabung_gambar_ke_pdf(
    daftar_jalur: Sequence[Path],
    tujuan: Path,
    ukuran: str = "a4",
    orientasi: str = "potret",
    margin: float = 36,
    satu_per_halaman: bool = True,
    kualitas: int = 88,
) -> Path:
    """
    Menyusun daftar gambar menjadi satu berkas PDF.

    Parameter:
        daftar_jalur: Lokasi gambar yang akan disusun.
        tujuan: Lokasi berkas PDF hasil.
        ukuran: Ukuran kertas tujuan atau "sesuai_gambar".
        orientasi: Orientasi halaman.
        margin: Margin halaman dalam poin.
        satu_per_halaman: Bila benar, satu gambar menempati satu halaman.
        kualitas: Kualitas kompresi JPEG.

    Hasil:
        Jalur berkas PDF hasil.
    """
    if not daftar_jalur:
        raise GalatPemrosesan("Tidak ada gambar yang dapat disusun menjadi PDF.")

    from reportlab.lib.utils import ImageReader

    if ukuran == "sesuai_gambar":
        halaman_pertama = buka_gambar(daftar_jalur[0])
        lebar = halaman_pertama.width * 0.75
        tinggi = halaman_pertama.height * 0.75
    else:
        lebar, tinggi = ukuran_kertas(ukuran, orientasi)

    penampung = io.BytesIO()
    lapisan = kanvas_reportlab.Canvas(penampung, pagesize=(lebar, tinggi))

    lebar_area = lebar - (margin * 2)
    tinggi_area = tinggi - (margin * 2)

    for jalur in daftar_jalur:
        gambar = buka_gambar(jalur)
        rasio = min(lebar_area / gambar.width, tinggi_area / gambar.height)
        lebar_gambar = gambar.width * rasio
        tinggi_gambar = gambar.height * rasio
        posisi_x = (lebar - lebar_gambar) / 2
        posisi_y = (tinggi - tinggi_gambar) / 2

        penampung_gambar = io.BytesIO()
        gambar.save(penampung_gambar, format="JPEG", quality=kualitas, optimize=True)
        penampung_gambar.seek(0)

        lapisan.drawImage(
            ImageReader(penampung_gambar),
            posisi_x,
            posisi_y,
            width=lebar_gambar,
            height=tinggi_gambar,
            preserveAspectRatio=True,
            mask="auto",
        )
        lapisan.showPage()

    lapisan.save()
    penampung.seek(0)

    tujuan = Path(tujuan)
    tujuan.parent.mkdir(parents=True, exist_ok=True)
    tujuan.write_bytes(penampung.getvalue())

    return tujuan


def ganti_ukuran_halaman(
    halaman: PageObject, lebar_baru: float, tinggi_baru: float, sesuaikan_isi: bool = True
) -> PageObject:
    """
    Mengubah ukuran halaman, dengan opsi menskalakan isi.

    Parameter:
        halaman: Halaman sumber.
        lebar_baru: Lebar tujuan dalam poin.
        tinggi_baru: Tinggi tujuan dalam poin.
        sesuaikan_isi: Bila benar, isi halaman diskalakan agar tetap proporsional.

    Hasil:
        Halaman baru berukuran sesuai permintaan.
    """
    from pypdf import Transformation

    lebar_lama = float(halaman.mediabox.width)
    tinggi_lama = float(halaman.mediabox.height)

    halaman_baru = PageObject.create_blank_page(width=lebar_baru, height=tinggi_baru)

    if sesuaikan_isi and lebar_lama > 0 and tinggi_lama > 0:
        skala = min(lebar_baru / lebar_lama, tinggi_baru / tinggi_lama)
        geser_x = (lebar_baru - lebar_lama * skala) / 2
        geser_y = (tinggi_baru - tinggi_lama * skala) / 2
        transformasi = Transformation().scale(skala).translate(geser_x, geser_y)
        halaman_baru.merge_transformed_page(halaman, transformasi)
    else:
        halaman_baru.merge_page(halaman)

    return halaman_baru


def potong_halaman(
    halaman: PageObject, atas: float, bawah: float, kiri: float, kanan: float
) -> PageObject:
    """
    Menerapkan pemotongan margin pada halaman.

    Parameter:
        halaman: Halaman sumber.
        atas: Margin atas dalam poin.
        bawah: Margin bawah dalam poin.
        kiri: Margin kiri dalam poin.
        kanan: Margin kanan dalam poin.

    Hasil:
        Halaman dengan kotak tampilan yang sudah dipangkas.
    """
    lebar = float(halaman.mediabox.width)
    tinggi = float(halaman.mediabox.height)

    kiri_baru = max(0.0, kiri)
    bawah_baru = max(0.0, bawah)
    kanan_baru = lebar - max(0.0, kanan)
    atas_baru = tinggi - max(0.0, atas)

    if kanan_baru - kiri_baru < 20 or atas_baru - bawah_baru < 20:
        raise GalatPemrosesan(
            "Margin pemotongan terlalu besar sehingga halaman menjadi kosong."
        )

    halaman.cropbox.lower_left = (kiri_baru, bawah_baru)
    halaman.cropbox.upper_right = (kanan_baru, atas_baru)
    halaman.mediabox.lower_left = (kiri_baru, bawah_baru)
    halaman.mediabox.upper_right = (kanan_baru, atas_baru)

    return halaman


def hitung_sidik_berkas(jalur: Path | str) -> str:
    """Menghitung sidik SHA-256 sebuah berkas."""
    import hashlib

    sidik = hashlib.sha256()
    with Path(jalur).open("rb") as berkas:
        for potongan in iter(lambda: berkas.read(1024 * 128), b""):
            sidik.update(potongan)
    return sidik.hexdigest()


def format_ukuran(ukuran_byte: int) -> str:
    """
    Mengubah ukuran byte menjadi teks yang mudah dibaca.

    Parameter:
        ukuran_byte: Ukuran dalam satuan byte.

    Hasil:
        Teks ukuran, misalnya "1,4 MB".
    """
    if not ukuran_byte:
        return "0 B"

    satuan = ["B", "KB", "MB", "GB", "TB"]
    nilai = float(ukuran_byte)
    indeks = 0

    while nilai >= 1024 and indeks < len(satuan) - 1:
        nilai /= 1024
        indeks += 1

    if indeks == 0:
        return f"{int(nilai)} {satuan[indeks]}"

    return f"{nilai:.1f}".replace(".", ",") + f" {satuan[indeks]}"


def nama_berkas_aman(nama: str, bawaan: str = "dokumen") -> str:
    """
    Menghasilkan nama berkas yang aman dipakai pada sistem berkas.

    Parameter:
        nama: Nama asli dari pengguna.
        bawaan: Nama cadangan bila hasil pembersihan kosong.

    Hasil:
        Nama berkas tanpa karakter berbahaya.
    """
    nama = (nama or "").strip()
    nama = Path(nama).name
    nama = re.sub(r"[^A-Za-z0-9._ -]", "", nama)
    nama = re.sub(r"\s+", " ", nama).strip(" .")

    if not nama:
        return bawaan

    if len(nama) > 180:
        akar, ekstensi = nama.rsplit(".", 1) if "." in nama else (nama, "")
        nama = akar[:160] + ("." + ekstensi if ekstensi else "")

    return nama


def pecah_nama_berkas(nama: str) -> tuple[str, str]:
    """Memisahkan nama berkas menjadi akar nama dan ekstensi."""
    jalur = Path(nama)
    return jalur.stem or "dokumen", jalur.suffix


def gabungkan_daftar(daftar: Iterable[str], pemisah: str = ", ") -> str:
    """Menggabungkan daftar teks dengan pemisah tertentu."""
    return pemisah.join(butir for butir in daftar if butir)


def halaman_dari_gambar(
    gambar: Image.Image, lebar: float, tinggi: float, kualitas: int = 88
) -> PageObject:
    """
    Mengubah gambar menjadi satu halaman PDF berukuran tertentu.

    Parameter:
        gambar: Gambar sumber dalam mode RGB.
        lebar: Lebar halaman dalam poin.
        tinggi: Tinggi halaman dalam poin.
        kualitas: Kualitas kompresi JPEG.

    Hasil:
        Halaman PDF baru yang berisi gambar sebagai isi penuh halaman.
    """
    from reportlab.lib.utils import ImageReader

    penampung_gambar = io.BytesIO()
    if gambar.mode != "RGB":
        gambar = gambar.convert("RGB")
    gambar.save(penampung_gambar, format="JPEG", quality=kualitas, optimize=True)
    penampung_gambar.seek(0)

    penampung_pdf = io.BytesIO()
    lapisan = kanvas_reportlab.Canvas(penampung_pdf, pagesize=(lebar, tinggi))
    lapisan.drawImage(
        ImageReader(penampung_gambar),
        0,
        0,
        width=lebar,
        height=tinggi,
        preserveAspectRatio=False,
        mask="auto",
    )
    lapisan.showPage()
    lapisan.save()
    penampung_pdf.seek(0)

    return PdfReader(penampung_pdf).pages[0]


def gambar_ke_bytes(gambar: Image.Image, format_gambar: str = "PNG", kualitas: int = 88) -> io.BytesIO:
    """Mengubah objek gambar menjadi penampung byte siap tulis."""
    penampung = io.BytesIO()
    format_atas = (format_gambar or "png").upper()

    if format_atas in {"JPG", "JPEG"}:
        if gambar.mode != "RGB":
            gambar = gambar.convert("RGB")
        gambar.save(penampung, format="JPEG", quality=kualitas, optimize=True)
    else:
        gambar.save(penampung, format="PNG", optimize=True)

    penampung.seek(0)
    return penampung
