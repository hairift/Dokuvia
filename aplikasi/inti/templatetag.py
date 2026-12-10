"""
Filter templat kustom Dokuvia.

Modul ini dimuat sebagai builtins sehingga filter dapat dipakai pada
seluruh templat tanpa perlu memuat pustaka terlebih dahulu.
"""

from __future__ import annotations

from datetime import datetime, timezone as zona_waktu

from django import template
from django.utils import timezone
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()

BULAN_INDONESIA = [
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
]

HARI_INDONESIA = [
    "Senin",
    "Selasa",
    "Rabu",
    "Kamis",
    "Jumat",
    "Sabtu",
    "Minggu",
]


@register.filter(name="ukuran_berkas")
def ukuran_berkas(nilai) -> str:
    """
    Mengubah ukuran byte menjadi teks yang mudah dibaca.

    Contoh: 1536 menjadi "1,5 KB".
    """
    try:
        ukuran = float(nilai or 0)
    except (TypeError, ValueError):
        return "0 B"

    satuan = ["B", "KB", "MB", "GB", "TB"]
    indeks = 0

    while ukuran >= 1024 and indeks < len(satuan) - 1:
        ukuran /= 1024
        indeks += 1

    if indeks == 0:
        return f"{int(ukuran)} B"

    return f"{ukuran:.1f}".replace(".", ",") + f" {satuan[indeks]}"


@register.filter(name="angka_indonesia")
def angka_indonesia(nilai) -> str:
    """Menampilkan angka dengan pemisah ribuan gaya Indonesia."""
    try:
        return f"{int(nilai):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "0"


@register.filter(name="tanggal_indonesia")
def tanggal_indonesia(nilai, format_panjang: bool = True) -> str:
    """
    Menampilkan tanggal dalam bahasa Indonesia.

    Contoh: "10 Desember 2026" atau "10 Des 2026".
    """
    if not nilai:
        return "-"

    if isinstance(nilai, str):
        try:
            nilai = datetime.fromisoformat(nilai)
        except ValueError:
            return nilai

    if timezone.is_aware(nilai):
        nilai = timezone.localtime(nilai)

    nama_bulan = BULAN_INDONESIA[nilai.month - 1]
    if not format_panjang:
        nama_bulan = nama_bulan[:3]

    return f"{nilai.day} {nama_bulan} {nilai.year}"


@register.filter(name="waktu_indonesia")
def waktu_indonesia(nilai) -> str:
    """Menampilkan tanggal dan jam dalam bahasa Indonesia."""
    if not nilai:
        return "-"

    if timezone.is_aware(nilai):
        nilai = timezone.localtime(nilai)

    return f"{tanggal_indonesia(nilai)} pukul {nilai.strftime('%H:%M')}"


@register.filter(name="waktu_relatif")
def waktu_relatif(nilai) -> str:
    """
    Menampilkan jarak waktu dalam bentuk yang mudah dibaca.

    Contoh: "3 menit lalu", "2 hari lalu".
    """
    if not nilai:
        return "-"

    sekarang = timezone.now()
    if timezone.is_naive(nilai):
        nilai = timezone.make_aware(nilai)

    selisih = sekarang - nilai
    detik = int(selisih.total_seconds())

    if detik < 0:
        return "baru saja"
    if detik < 60:
        return "baru saja"
    if detik < 3600:
        return f"{detik // 60} menit lalu"
    if detik < 86400:
        return f"{detik // 3600} jam lalu"
    if detik < 2592000:
        return f"{detik // 86400} hari lalu"
    if detik < 31536000:
        return f"{detik // 2592000} bulan lalu"
    return f"{detik // 31536000} tahun lalu"


@register.filter(name="hari_indonesia")
def hari_indonesia(nilai) -> str:
    """Menampilkan nama hari dalam bahasa Indonesia."""
    if not nilai:
        return "-"
    if timezone.is_aware(nilai):
        nilai = timezone.localtime(nilai)
    return HARI_INDONESIA[nilai.weekday()]


@register.filter(name="potong_tengah")
def potong_tengah(teks, panjang: int = 40) -> str:
    """Memotong teks panjang di tengah agar ekstensi tetap terlihat."""
    teks = str(teks or "")
    try:
        batas = int(panjang)
    except (TypeError, ValueError):
        batas = 40

    if len(teks) <= batas:
        return teks

    separuh = max(6, (batas - 3) // 2)
    return f"{teks[:separuh]}...{teks[-separuh:]}"


@register.filter(name="warna_status")
def warna_status(status: str) -> str:
    """
    Mengembalikan kelas warna Tailwind sesuai status pekerjaan.

    Dipakai untuk memberi penanda visual yang konsisten pada lencana status.
    """
    peta = {
        "menunggu": "status-menunggu",
        "antrean": "status-antrean",
        "diproses": "status-diproses",
        "selesai": "status-selesai",
        "gagal": "status-gagal",
        "kedaluwarsa": "status-kedaluwarsa",
        "dibatalkan": "status-dibatalkan",
    }
    return peta.get(str(status), "status-menunggu")


@register.filter(name="ikon_status")
def ikon_status(status: str) -> str:
    """Mengembalikan nama ikon Lucide sesuai status pekerjaan."""
    peta = {
        "menunggu": "clock",
        "antrean": "list-ordered",
        "diproses": "loader-circle",
        "selesai": "circle-check",
        "gagal": "circle-x",
        "kedaluwarsa": "timer-off",
        "dibatalkan": "ban",
    }
    return peta.get(str(status), "clock")


@register.filter(name="persen")
def persen(nilai, total) -> str:
    """Menghitung persentase dengan pengaman pembagian nol."""
    try:
        angka_nilai = float(nilai or 0)
        angka_total = float(total or 0)
    except (TypeError, ValueError):
        return "0%"

    if angka_total == 0:
        return "0%"

    return f"{(angka_nilai / angka_total) * 100:.0f}%"


@register.filter(name="boleh_diakses")
def boleh_diakses(pekerjaan, pengguna) -> bool:
    """Memeriksa hak akses pekerjaan dari templat."""
    if pekerjaan is None:
        return False
    kunci = ""
    if hasattr(pengguna, "kunci_tamu"):
        kunci = pengguna.kunci_tamu
    return pekerjaan.boleh_diakses_oleh(pengguna, kunci)


@register.simple_tag(takes_context=True)
def url_dengan_bahasa(context, kode_bahasa: str) -> str:
    """
    Menghasilkan URL halaman saat ini dengan parameter bahasa tertentu.

    Parameter:
        context: Konteks templat.
        kode_bahasa: Kode bahasa tujuan, misalnya "en".
    """
    request = context.get("request")
    if request is None:
        return f"?bahasa={kode_bahasa}"

    parameter = request.GET.copy()
    parameter["bahasa"] = kode_bahasa
    return f"{request.path}?{parameter.urlencode()}"


@register.simple_tag(takes_context=True)
def url_dengan_tema(context, tema: str) -> str:
    """Menghasilkan URL halaman saat ini dengan preferensi tema tertentu."""
    request = context.get("request")
    if request is None:
        return f"?tema={tema}"

    parameter = request.GET.copy()
    parameter["tema"] = tema
    return f"{request.path}?{parameter.urlencode()}"


@register.simple_tag
def ikon(nama: str, kelas: str = "ikon", ukuran: int = 20) -> str:
    """
    Menghasilkan penanda tempat ikon Lucide.

    Ikon digambar oleh pustaka Lucide di sisi peramban melalui atribut
    data-lucide. Pendekatan ini menjaga HTML tetap ringan dan konsisten.
    """
    nama_aman = "".join(karakter for karakter in str(nama) if karakter.isalnum() or karakter == "-")
    return format_html(
        '<i data-lucide="{}" class="{}" style="width:{}px;height:{}px" aria-hidden="true"></i>',
        nama_aman,
        kelas,
        ukuran,
        ukuran,
    )


@register.filter(name="aman_html")
def aman_html(teks: str) -> str:
    """Menandai teks sebagai HTML aman setelah di-escape pemanggil."""
    return mark_safe(teks)


@register.filter(name="lookup")
def lookup(kamus, kunci):
    """
    Mengambil nilai dari kamus berdasarkan kunci.

    Filter ini melengkapi keterbatasan sintaks templat Django yang tidak
    dapat mengindeks kamus dengan variabel secara langsung.

    Parameter:
        kamus: Struktur data bertipe kamus.
        kunci: Kunci yang dicari.

    Hasil:
        Nilai yang ditemukan, atau string kosong bila tidak ada.
    """
    if kamus is None:
        return ""

    try:
        return kamus.get(kunci, "")
    except AttributeError:
        try:
            return kamus[kunci]
        except (KeyError, IndexError, TypeError):
            return ""


@register.filter(name="jumlah")
def jumlah(nilai) -> int:
    """Mengembalikan jumlah elemen pada sebuah koleksi."""
    try:
        return len(nilai)
    except TypeError:
        return 0


@register.filter(name="punya_sandi")
def punya_sandi(nama_parameter: str) -> bool:
    """
    Menandakan apakah sebuah parameter berisi rahasia.

    Dipakai untuk memilih kendali sandi beserta tombol tampilkan sandi,
    bukan kendali teks biasa.
    """
    return "sandi" in str(nama_parameter).lower()


@register.filter(name="jenis_berkas")
def jenis_berkas(alat) -> str:
    """Mengembalikan daftar ekstensi yang diterima sebuah alat."""
    try:
        return alat.terima_atribut
    except AttributeError:
        return ".pdf"


@register.filter(name="rentang")
def rentang(jumlah) -> range:
    """
    Menghasilkan urutan angka 1 sampai jumlah.

    Dipakai untuk mengulang elemen sebanyak jumlah tertentu, misalnya
    saat menampilkan seluruh halaman dokumen pada pembaca PDF.

    Parameter:
        jumlah: Batas atas urutan.

    Hasil:
        Objek range dari 1 sampai jumlah.
    """
    try:
        batas = int(jumlah or 0)
    except (TypeError, ValueError):
        return range(0)

    return range(1, max(0, batas) + 1)
