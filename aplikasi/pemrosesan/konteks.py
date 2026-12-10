"""
Konteks pemrosesan.

Objek konteks dibawa ke setiap fungsi layanan alat. Melalui objek ini
layanan membaca berkas masukan, parameter formulir, melaporkan kemajuan,
dan menuliskan berkas keluaran tanpa mengetahui detail HTTP maupun
detail penyimpanan basis data.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from aplikasi.pemrosesan.models import BerkasDokumen, PekerjaanPemrosesan


class GalatPemrosesan(Exception):
    """
    Galat yang aman ditampilkan kepada pengguna.

    Pesan pada galat ini sudah diperiksa agar tidak membocorkan jalur
    sistem berkas atau detail internal lainnya.
    """


@dataclass
class KeluaranDokumen:
    """Satu berkas hasil pemrosesan."""

    jalur: Path
    nama: str
    tipe_mime: str = "application/pdf"
    jumlah_halaman: int = 0


@dataclass
class KonteksPemrosesan:
    """
    Wadah data dan utilitas untuk satu eksekusi layanan alat.

    Atribut:
        pekerjaan: Rekaman pekerjaan yang sedang dijalankan.
        berkas_masukan: Daftar metadata berkas masukan.
        parameter: Nilai parameter formulir yang sudah divalidasi.
        direktori_kerja: Direktori sementara khusus pekerjaan ini.
        direktori_keluaran: Direktori tempat hasil ditulis.
        pelapor: Callback untuk melaporkan kemajuan ke mesin pemrosesan.
    """

    pekerjaan: PekerjaanPemrosesan
    berkas_masukan: list[BerkasDokumen]
    parameter: dict[str, Any]
    direktori_kerja: Path
    direktori_keluaran: Path
    pelapor: Callable[[int, str], None] | None = None
    _keluaran: list[KeluaranDokumen] = field(default_factory=list)
    pesan_terakhir: str = ""

    # ------------------------------------------------------------------
    # Berkas masukan
    # ------------------------------------------------------------------

    @property
    def jalur_masukan(self) -> list[Path]:
        """Daftar jalur fisik seluruh berkas masukan."""
        return [berkas.jalur_lengkap for berkas in self.berkas_masukan]

    @property
    def nama_masukan(self) -> list[str]:
        """Daftar nama asli seluruh berkas masukan."""
        return [berkas.nama_asli for berkas in self.berkas_masukan]

    def masukan(self, indeks: int = 0) -> Path:
        """
        Mengembalikan jalur berkas masukan berdasarkan urutan.

        Parameter:
            indeks: Urutan berkas dimulai dari nol.

        Hasil:
            Jalur fisik berkas masukan.
        """
        if not self.berkas_masukan:
            raise GalatPemrosesan("Tidak ada berkas masukan yang tersedia.")
        if indeks >= len(self.berkas_masukan):
            raise GalatPemrosesan("Berkas masukan yang diminta tidak ditemukan.")
        jalur = self.berkas_masukan[indeks].jalur_lengkap
        if not jalur.is_file():
            raise GalatPemrosesan("Berkas masukan sudah tidak tersedia di penyimpanan.")
        return jalur

    def berkas_pendamping(self, jenis_mime_awal: str) -> list[BerkasDokumen]:
        """Mengembalikan berkas masukan tambahan berdasarkan awalan tipe MIME."""
        return [
            berkas
            for berkas in self.berkas_masukan[1:]
            if berkas.tipe_mime.startswith(jenis_mime_awal)
        ]

    # ------------------------------------------------------------------
    # Parameter
    # ------------------------------------------------------------------

    def ambil(self, nama: str, bawaan: Any = None) -> Any:
        """Membaca nilai parameter formulir."""
        nilai = self.parameter.get(nama)
        if nilai is None or nilai == "":
            return bawaan
        return nilai

    def ambil_teks(self, nama: str, bawaan: str = "") -> str:
        """Membaca parameter sebagai teks yang sudah dirapikan."""
        nilai = self.ambil(nama, bawaan)
        return str(nilai).strip() if nilai is not None else ""

    def ambil_angka(self, nama: str, bawaan: float = 0) -> float:
        """Membaca parameter sebagai angka."""
        nilai = self.ambil(nama)
        if nilai is None:
            return bawaan
        try:
            return float(str(nilai).replace(",", "."))
        except (TypeError, ValueError):
            return bawaan

    def ambil_bulat(self, nama: str, bawaan: int = 0) -> int:
        """Membaca parameter sebagai bilangan bulat."""
        return int(round(self.ambil_angka(nama, bawaan)))

    def ambil_boolean(self, nama: str, bawaan: bool = False) -> bool:
        """Membaca parameter sebagai nilai boolean."""
        nilai = self.ambil(nama)
        if nilai is None:
            return bawaan
        if isinstance(nilai, bool):
            return nilai
        return str(nilai).strip().lower() in {"1", "true", "ya", "yes", "on"}

    def ambil_pilihan(self, nama: str, bawaan: str = "") -> str:
        """Membaca parameter pilihan sebagai teks."""
        return self.ambil_teks(nama, bawaan)

    # ------------------------------------------------------------------
    # Keluaran dan kemajuan
    # ------------------------------------------------------------------

    def laporkan(self, persen: int, pesan: str = "") -> None:
        """Melaporkan kemajuan pemrosesan ke mesin."""
        if pesan:
            self.pesan_terakhir = pesan
        if self.pelapor:
            self.pelapor(persen, pesan)

    def tambah_keluaran(
        self,
        jalur: Path | str,
        nama: str | None = None,
        tipe_mime: str = "application/pdf",
        jumlah_halaman: int = 0,
    ) -> KeluaranDokumen:
        """
        Mendaftarkan satu berkas hasil pemrosesan.

        Parameter:
            jalur: Lokasi berkas hasil.
            nama: Nama tampilan berkas. Bila kosong, memakai nama berkas asli.
            tipe_mime: Tipe MIME berkas hasil.
            jumlah_halaman: Jumlah halaman bila berkas berupa PDF.

        Hasil:
            Rekaman keluaran yang sudah didaftarkan.
        """
        jalur = Path(jalur)
        if not jalur.is_file():
            raise GalatPemrosesan("Berkas hasil gagal dibuat.")

        if jalur.stat().st_size == 0:
            raise GalatPemrosesan("Berkas hasil kosong dan tidak dapat dipakai.")

        keluaran = KeluaranDokumen(
            jalur=jalur,
            nama=nama or jalur.name,
            tipe_mime=tipe_mime,
            jumlah_halaman=jumlah_halaman,
        )
        self._keluaran.append(keluaran)
        return keluaran

    @property
    def keluaran(self) -> list[KeluaranDokumen]:
        """Daftar berkas hasil yang sudah didaftarkan."""
        return self._keluaran

    @property
    def ada_keluaran(self) -> bool:
        """Menandakan apakah layanan sudah menghasilkan berkas."""
        return bool(self._keluaran)

    # ------------------------------------------------------------------
    # Direktori sementara
    # ------------------------------------------------------------------

    def direktori_sementara(self, nama: str = "kerja") -> Path:
        """Membuat subdirektori sementara di dalam direktori kerja."""
        jalur = self.direktori_kerja / nama
        jalur.mkdir(parents=True, exist_ok=True)
        return jalur

    def bersihkan(self) -> None:
        """Menghapus direktori kerja sementara setelah pemrosesan selesai."""
        shutil.rmtree(self.direktori_kerja, ignore_errors=True)
