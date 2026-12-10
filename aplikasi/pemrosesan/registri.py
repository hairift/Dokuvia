"""
Registri alat Dokuvia.

Modul ini menjadi satu sumber kebenaran untuk seluruh alat pemrosesan.
Setiap alat dideklarasikan sebagai data (nama, kategori, parameter, jenis
masukan) dan dihubungkan dengan fungsi layanan melalui penanda
daftarkan_layanan.

Pendekatan deklaratif ini menjaga antarmuka, validasi, dan mesin
pemrosesan tetap konsisten tanpa menduplikasi logika di banyak tempat.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterable

# ---------------------------------------------------------------------------
# Kategori alat
# ---------------------------------------------------------------------------

KATEGORI_ALAT: dict[str, dict[str, str]] = {
    "atur": {
        "nama": "Atur Halaman",
        "ringkasan": "Gabungkan, pisahkan, putar, dan susun ulang halaman dokumen.",
        "ikon": "layers",
    },
    "konversi": {
        "nama": "Konversi",
        "ringkasan": "Ubah dokumen antarformat tanpa kehilangan struktur penting.",
        "ikon": "repeat",
    },
    "sunting": {
        "nama": "Sunting dan Anotasi",
        "ringkasan": "Tambahkan teks, gambar, bentuk, dan penanda pada halaman.",
        "ikon": "pen-tool",
    },
    "optimasi": {
        "nama": "Kompresi dan Optimasi",
        "ringkasan": "Perkecil ukuran berkas dan rapikan sumber daya di dalamnya.",
        "ikon": "minimize",
    },
    "keamanan": {
        "nama": "Keamanan Dokumen",
        "ringkasan": "Kunci, redaksi, tanda tangani, dan verifikasi dokumen.",
        "ikon": "shield",
    },
    "ocr": {
        "nama": "OCR dan Kecerdasan Dokumen",
        "ringkasan": "Kenali teks pada dokumen pindaian dan ekstrak isinya.",
        "ikon": "scan-text",
    },
    "lanjutan": {
        "nama": "Alat Lanjutan",
        "ringkasan": "Periksa struktur dokumen dan ambil bagian tersembunyi.",
        "ikon": "wrench",
    },
}

URUTAN_KATEGORI = ["atur", "konversi", "sunting", "optimasi", "keamanan", "ocr", "lanjutan"]

# ---------------------------------------------------------------------------
# Jenis masukan yang didukung
# ---------------------------------------------------------------------------

JENIS_MASUKAN: dict[str, dict[str, Any]] = {
    "pdf": {
        "label": "Dokumen PDF",
        "ekstensi": (".pdf",),
        "mime": ("application/pdf",),
        "batas_mb": 50,
    },
    "gambar": {
        "label": "Gambar",
        "ekstensi": (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp", ".gif"),
        "mime": ("image/jpeg", "image/png", "image/webp", "image/tiff", "image/bmp", "image/gif"),
        "batas_mb": 25,
    },
    "word": {
        "label": "Dokumen Word",
        "ekstensi": (".docx", ".doc", ".rtf", ".odt"),
        "mime": (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/msword",
            "application/rtf",
            "application/vnd.oasis.opendocument.text",
        ),
        "batas_mb": 50,
    },
    "excel": {
        "label": "Berkas Excel",
        "ekstensi": (".xlsx", ".xls", ".csv", ".ods"),
        "mime": (
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "application/vnd.ms-excel",
            "text/csv",
            "application/vnd.oasis.opendocument.spreadsheet",
        ),
        "batas_mb": 50,
    },
    "powerpoint": {
        "label": "Presentasi",
        "ekstensi": (".pptx", ".ppt", ".odp"),
        "mime": (
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            "application/vnd.ms-powerpoint",
            "application/vnd.oasis.opendocument.presentation",
        ),
        "batas_mb": 50,
    },
    "teks": {
        "label": "Berkas teks",
        "ekstensi": (".txt", ".md", ".markdown", ".csv", ".json"),
        "mime": ("text/plain", "text/markdown", "text/csv", "application/json"),
        "batas_mb": 10,
    },
    "html": {
        "label": "Berkas HTML",
        "ekstensi": (".html", ".htm"),
        "mime": ("text/html",),
        "batas_mb": 10,
    },
    "odf": {
        "label": "Dokumen OpenDocument",
        "ekstensi": (".odt", ".ods", ".odp", ".odg"),
        "mime": (
            "application/vnd.oasis.opendocument.text",
            "application/vnd.oasis.opendocument.spreadsheet",
            "application/vnd.oasis.opendocument.presentation",
        ),
        "batas_mb": 50,
    },
    "sertifikat": {
        "label": "Sertifikat PKCS#12",
        "ekstensi": (".p12", ".pfx"),
        "mime": (
            "application/x-pkcs12",
            "application/pkcs12",
            "application/octet-stream",
        ),
        "batas_mb": 5,
    },
}

# ---------------------------------------------------------------------------
# Definisi parameter
# ---------------------------------------------------------------------------

JENIS_PARAMETER = (
    "teks",
    "teks_panjang",
    "angka",
    "pilihan",
    "boolean",
    "warna",
    "rentang",
    "berkas_gambar",
)


@dataclass(frozen=True)
class Parameter:
    """
    Mendeskripsikan satu masukan tambahan pada formulir alat.

    Atribut:
        nama: Kunci parameter yang dipakai oleh layanan.
        label: Teks yang ditampilkan pada formulir.
        jenis: Jenis kendali formulir.
        bawaan: Nilai awal.
        pilihan: Daftar pasangan nilai dan label untuk jenis pilihan.
        bantuan: Keterangan tambahan di bawah kendali.
        wajib: Menandakan parameter harus diisi.
        minimum: Batas bawah untuk jenis angka.
        maksimum: Batas atas untuk jenis angka.
        satuan: Satuan nilai, misalnya "pt" atau "mm".
        bergantung_pada: Nama parameter lain yang harus terisi agar parameter ini aktif.
    """

    nama: str
    label: str
    jenis: str = "teks"
    bawaan: Any = ""
    pilihan: tuple[tuple[str, str], ...] = ()
    bantuan: str = ""
    wajib: bool = False
    minimum: float | None = None
    maksimum: float | None = None
    satuan: str = ""
    bergantung_pada: str = ""

    def nilai_bawaan(self) -> Any:
        """Mengembalikan nilai bawaan sesuai jenis parameter."""
        if self.jenis == "boolean":
            return bool(self.bawaan)
        if self.jenis == "angka":
            return self.bawaan if self.bawaan != "" else (self.minimum or 0)
        return self.bawaan


# ---------------------------------------------------------------------------
# Definisi alat
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Alat:
    """
    Mendeskripsikan satu alat pemrosesan dokumen.

    Atribut:
        kode: Pengenal unik yang dipakai pada URL dan basis data.
        nama: Nama tampilan alat.
        ringkasan: Penjelasan singkat satu kalimat.
        kategori: Kunci kategori pada KATEGORI_ALAT.
        ikon: Nama ikon Lucide.
        masukan: Jenis berkas yang diterima.
        minimal_berkas: Jumlah berkas minimal.
        maksimal_berkas: Jumlah berkas maksimal.
        parameter: Daftar parameter formulir.
        mesin: Dependensi eksternal yang dibutuhkan.
        unggulan: Menandakan alat ditampilkan pada bagian unggulan.
        kata_kunci: Kata kunci tambahan untuk pencarian.
        hasil_banyak: Menandakan alat dapat menghasilkan lebih dari satu berkas.
        catatan: Keterbatasan atau penjelasan tambahan yang ditampilkan ke pengguna.
    """

    kode: str
    nama: str
    ringkasan: str
    kategori: str
    ikon: str
    masukan: tuple[str, ...] = ("pdf",)
    minimal_berkas: int = 1
    maksimal_berkas: int = 1
    parameter: tuple[Parameter, ...] = ()
    mesin: tuple[str, ...] = ()
    unggulan: bool = False
    kata_kunci: str = ""
    hasil_banyak: bool = False
    catatan: str = ""
    contoh: str = ""
    tersembunyi: bool = False

    @property
    def kategori_nama(self) -> str:
        """Nama kategori yang dapat dibaca manusia."""
        return KATEGORI_ALAT.get(self.kategori, {}).get("nama", self.kategori)

    @property
    def terima_atribut(self) -> str:
        """Nilai atribut accept untuk kendali unggah berkas."""
        ekstensi: list[str] = []
        for jenis in self.masukan:
            ekstensi.extend(JENIS_MASUKAN.get(jenis, {}).get("ekstensi", ()))
        return ",".join(dict.fromkeys(ekstensi))

    @property
    def label_masukan(self) -> str:
        """Label jenis berkas yang diterima."""
        label = [JENIS_MASUKAN.get(jenis, {}).get("label", jenis) for jenis in self.masukan]
        return " atau ".join(dict.fromkeys(label))

    @property
    def butuh_banyak_berkas(self) -> bool:
        """Menandakan alat menerima lebih dari satu berkas."""
        return self.maksimal_berkas > 1

    def ambil_parameter(self, nama: str) -> Parameter | None:
        """Mencari parameter berdasarkan nama."""
        for parameter in self.parameter:
            if parameter.nama == nama:
                return parameter
        return None


# ---------------------------------------------------------------------------
# Penyimpanan registri
# ---------------------------------------------------------------------------

_REGISTRI_ALAT: dict[str, Alat] = {}
_REGISTRI_LAYANAN: dict[str, Callable[..., Any]] = {}


def daftarkan_alat(alat: Alat) -> Alat:
    """Mendaftarkan satu alat ke registri global."""
    if alat.kode in _REGISTRI_ALAT:
        raise ValueError(f"Kode alat '{alat.kode}' sudah terdaftar.")
    if alat.kategori not in KATEGORI_ALAT:
        raise ValueError(f"Kategori '{alat.kategori}' tidak dikenal pada alat '{alat.kode}'.")
    _REGISTRI_ALAT[alat.kode] = alat
    return alat


def daftarkan_layanan(kode_alat: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """
    Penanda untuk menghubungkan fungsi layanan dengan kode alat.

    Parameter:
        kode_alat: Kode alat yang dilayani fungsi tersebut.
    """

    def pembungkus(fungsi: Callable[..., Any]) -> Callable[..., Any]:
        if kode_alat in _REGISTRI_LAYANAN:
            raise ValueError(f"Layanan untuk alat '{kode_alat}' sudah terdaftar.")
        _REGISTRI_LAYANAN[kode_alat] = fungsi
        return fungsi

    return pembungkus


def ambil_alat(kode: str) -> Alat | None:
    """Mengembalikan definisi alat berdasarkan kode, atau None bila tidak ada."""
    return _REGISTRI_ALAT.get(kode)


# Penanda nama parameter yang nilainya dianggap rahasia. Parameter seperti ini
# memakai kendali sandi pada formulir, tidak ditampilkan kembali kepada
# pengguna, dan dibersihkan dari basis data setelah pemrosesan selesai.
PENANDA_RAHASIA = "sandi"


def nama_parameter_rahasia(alat: Alat | None) -> list[str]:
    """
    Mengembalikan nama parameter yang nilainya bersifat rahasia.

    Parameter:
        alat: Definisi alat, boleh None.

    Hasil:
        Daftar nama parameter rahasia pada alat tersebut.
    """
    if alat is None:
        return []
    return [
        parameter.nama
        for parameter in alat.parameter
        if PENANDA_RAHASIA in parameter.nama.lower()
    ]


def parameter_tanpa_rahasia(alat: Alat | None, parameter: dict | None) -> dict:
    """
    Menyalin parameter tanpa menyertakan nilai yang bersifat rahasia.

    Parameter:
        alat: Definisi alat.
        parameter: Parameter asli.

    Hasil:
        Salinan parameter tanpa kunci rahasia.
    """
    if not parameter:
        return {}

    rahasia = set(nama_parameter_rahasia(alat))
    return {
        kunci: nilai
        for kunci, nilai in parameter.items()
        if kunci not in rahasia
    }


def ambil_layanan(kode: str) -> Callable[..., Any] | None:
    """Mengembalikan fungsi layanan berdasarkan kode alat."""
    return _REGISTRI_LAYANAN.get(kode)


def semua_alat() -> list[Alat]:
    """Mengembalikan seluruh alat publik yang terdaftar sesuai urutan kategori."""
    hasil: list[Alat] = []
    for kategori in URUTAN_KATEGORI:
        alat_kategori = [
            alat
            for alat in _REGISTRI_ALAT.values()
            if alat.kategori == kategori and not alat.tersembunyi
        ]
        hasil.extend(sorted(alat_kategori, key=lambda butir: butir.nama))
    return hasil


def alat_unggulan() -> list[Alat]:
    """Mengembalikan alat yang ditandai sebagai unggulan."""
    return [alat for alat in semua_alat() if alat.unggulan]


def alat_per_kategori() -> dict[str, list[Alat]]:
    """Mengelompokkan seluruh alat berdasarkan kategori."""
    kelompok: dict[str, list[Alat]] = {kategori: [] for kategori in URUTAN_KATEGORI}
    for alat in semua_alat():
        kelompok.setdefault(alat.kategori, []).append(alat)
    return kelompok


def cari_alat(kata_kunci: str) -> list[Alat]:
    """
    Mencari alat berdasarkan nama, ringkasan, atau kata kunci.

    Pencarian tidak membedakan huruf besar dan kecil serta mencocokkan
    sebagian kata.
    """
    kueri = (kata_kunci or "").strip().lower()
    if not kueri:
        return semua_alat()

    hasil = []
    for alat in semua_alat():
        bahan = " ".join(
            [alat.nama, alat.ringkasan, alat.kata_kunci, alat.kategori_nama, alat.kode]
        ).lower()
        if kueri in bahan:
            hasil.append(alat)
    return hasil


def kode_alat_terdaftar() -> Iterable[str]:
    """Mengembalikan seluruh kode alat yang terdaftar."""
    return _REGISTRI_ALAT.keys()


def periksa_kelengkapan() -> dict[str, list[str]]:
    """
    Memeriksa konsistensi registri alat dan layanan.

    Hasil:
        Kamus berisi daftar alat tanpa layanan dan layanan tanpa alat.
        Berguna untuk pemeriksaan kesehatan aplikasi dan pengujian.
    """
    alat_tanpa_layanan = sorted(set(_REGISTRI_ALAT) - set(_REGISTRI_LAYANAN))
    layanan_tanpa_alat = sorted(set(_REGISTRI_LAYANAN) - set(_REGISTRI_ALAT))
    return {
        "alat_tanpa_layanan": alat_tanpa_layanan,
        "layanan_tanpa_alat": layanan_tanpa_alat,
    }
