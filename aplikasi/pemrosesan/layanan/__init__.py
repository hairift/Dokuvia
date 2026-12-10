"""
Pemuatan seluruh layanan pemrosesan Dokuvia.

Modul ini mengimpor setiap modul layanan agar penanda daftarkan_layanan
dijalankan dan registri alat menjadi lengkap.
"""

from __future__ import annotations

# Urutan impor tidak memengaruhi hasil, namun diurutkan sesuai kategori
# alat agar mudah ditelusuri.
from aplikasi.pemrosesan.layanan import (  # noqa: F401
    anotasi,
    bandingkan,
    dasar,
    ekstraksi,
    formulir,
    halaman,
    hias,
    keamanan,
    konversi_keluar,
    konversi_masuk,
    metadata,
    ocr,
    optimasi,
    redaksi,
    tanda_tangan,
    tata_letak,
)
from aplikasi.penyunting_pdf import layanan as layanan_penyunting  # noqa: F401

_modul = (
    anotasi,
    bandingkan,
    ekstraksi,
    formulir,
    halaman,
    hias,
    keamanan,
    konversi_keluar,
    konversi_masuk,
    layanan_penyunting,
    metadata,
    ocr,
    optimasi,
    redaksi,
    tanda_tangan,
    tata_letak,
)


def muat_semua() -> None:
    """Memastikan seluruh modul layanan sudah dimuat."""
    # Impor di atas sudah menjalankan pendaftaran; fungsi ini hanya
    # memastikan modul tetap dirujuk agar tidak dihapus oleh pengoptimal.
    assert len(_modul) > 0
