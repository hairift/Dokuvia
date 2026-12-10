"""
Layanan pengisian dan pembuatan kolom formulir PDF.

Pengisian memakai mekanisme AcroForm standar sehingga hasilnya tetap
dapat dibaca oleh aplikasi pembaca PDF lain.
"""

from __future__ import annotations

from pypdf import PdfWriter
from pypdf.generic import (
    ArrayObject,
    BooleanObject,
    DictionaryObject,
    NameObject,
    NumberObject,
    TextStringObject,
)

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.registri import daftarkan_layanan


def _urai_nilai(nilai_teks: str) -> dict[str, str]:
    """
    Mengurai isian formulir berbentuk "nama=nilai" per baris.

    Parameter:
        nilai_teks: Teks isian dari pengguna.

    Hasil:
        Kamus nama kolom dan nilainya.
    """
    hasil: dict[str, str] = {}

    for baris in (nilai_teks or "").splitlines():
        baris = baris.strip()
        if not baris or "=" not in baris:
            continue
        nama, _, nilai = baris.partition("=")
        nama = nama.strip()
        if nama:
            hasil[nama] = nilai.strip()

    return hasil


@daftarkan_layanan("isi-formulir")
def isi_formulir(konteks: KonteksPemrosesan) -> None:
    """
    Mengisi kolom formulir yang sudah ada di dalam dokumen.

    Parameter formulir:
        nilai: Isian berbentuk nama_kolom=nilai per baris.
        ratakan: Meratakan formulir setelah diisi.
    """
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    isian = _urai_nilai(konteks.ambil_teks("nilai"))

    if not isian:
        raise GalatPemrosesan(
            "Isi minimal satu kolom dengan format nama_kolom=nilai, satu baris untuk setiap kolom."
        )

    pembaca = dasar.buka_pdf(jalur)

    kolom_tersedia = _daftar_kolom(pembaca)
    if not kolom_tersedia:
        raise GalatPemrosesan(
            "Dokumen ini tidak memiliki kolom formulir. Gunakan alat Buat Kolom Formulir "
            "untuk menambahkan kolom terlebih dahulu."
        )

    tidak_dikenal = [nama for nama in isian if nama not in kolom_tersedia]
    if tidak_dikenal:
        raise GalatPemrosesan(
            "Nama kolom berikut tidak ditemukan pada dokumen: "
            + ", ".join(sorted(tidak_dikenal)[:6])
            + ". Kolom yang tersedia: "
            + ", ".join(sorted(kolom_tersedia)[:10])
            + "."
        )

    penulis = PdfWriter()
    penulis.append(pembaca)

    try:
        penulis.update_page_form_field_values(
            None,
            isian,
            auto_regenerate=False,
            flatten=konteks.ambil_boolean("ratakan"),
        )
    except Exception as galat:  # noqa: BLE001
        raise GalatPemrosesan("Formulir gagal diisi. Periksa jenis kolom pada dokumen.") from galat

    tujuan = konteks.direktori_keluaran / f"{akar}-terisi.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))

    konteks.laporkan(96, f"{len(isian)} kolom formulir berhasil diisi")


def _daftar_kolom(pembaca) -> dict[str, str]:
    """
    Mengumpulkan nama kolom formulir beserta jenisnya.

    Hasil:
        Kamus nama kolom dan jenis kolom.
    """
    kolom: dict[str, str] = {}

    try:
        akar = pembaca.trailer["/Root"]
        akroform = akar.get("/AcroForm")
        if not akroform:
            return kolom
        akroform = akroform.get_object()
        bidang = akroform.get("/Fields", [])
    except Exception:  # noqa: BLE001
        return kolom

    def telusuri(daftar) -> None:
        for rujukan in daftar:
            try:
                entri = rujukan.get_object()
            except Exception:  # noqa: BLE001
                continue

            nama = entri.get("/T")
            if nama:
                jenis = entri.get("/FT", "")
                kolom[str(nama)] = str(jenis)

            anak = entri.get("/Kids")
            if anak:
                telusuri(anak)

    telusuri(bidang)
    return kolom


@daftarkan_layanan("buat-formulir")
def buat_formulir(konteks: KonteksPemrosesan) -> None:
    """
    Menambahkan kolom formulir baru pada halaman.

    Parameter formulir:
        nama_kolom, jenis_kolom, halaman, x, y, lebar, tinggi.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    nama_kolom = konteks.ambil_teks("nama_kolom", "kolom_1")
    jenis_kolom = konteks.ambil_pilihan("jenis_kolom", "teks")

    if not nama_kolom.replace("_", "").isalnum():
        raise GalatPemrosesan(
            "Nama kolom hanya boleh berisi huruf, angka, dan garis bawah tanpa spasi."
        )

    nomor_halaman = max(1, min(total, konteks.ambil_bulat("halaman", 1) or 1))
    x = max(0.0, konteks.ambil_angka("x", 72))
    y = max(0.0, konteks.ambil_angka("y", 72))
    lebar = max(20.0, konteks.ambil_angka("lebar", 200))
    tinggi = max(10.0, konteks.ambil_angka("tinggi", 24))

    penulis = PdfWriter()
    penulis.append(pembaca)

    halaman = penulis.pages[nomor_halaman - 1]
    tinggi_halaman = float(halaman.mediabox.height)

    # Koordinat masukan dihitung dari tepi atas halaman.
    kotak = [x, tinggi_halaman - y - tinggi, x + lebar, tinggi_halaman - y]

    bidang = DictionaryObject()
    bidang[NameObject("/Type")] = NameObject("/Annot")
    bidang[NameObject("/Subtype")] = NameObject("/Widget")
    bidang[NameObject("/FT")] = NameObject("/Btn" if jenis_kolom == "centang" else "/Tx")
    bidang[NameObject("/T")] = TextStringObject(nama_kolom)
    bidang[NameObject("/Rect")] = ArrayObject([NumberObject(int(nilai)) for nilai in kotak])
    bidang[NameObject("/F")] = NumberObject(4)
    bidang[NameObject("/DA")] = TextStringObject("/Helv 10 Tf 0 g")

    if jenis_kolom == "centang":
        bidang[NameObject("/V")] = NameObject("/Off")
    else:
        bidang[NameObject("/V")] = TextStringObject("")

    rujukan_bidang = penulis._add_object(bidang)

    anotasi = halaman.get("/Annots")
    if anotasi is None:
        halaman[NameObject("/Annots")] = ArrayObject([rujukan_bidang])
    else:
        anotasi.append(rujukan_bidang)

    akar = penulis._root_object
    akroform = akar.get("/AcroForm")
    if akroform is None:
        akroform = DictionaryObject()
        akar[NameObject("/AcroForm")] = akroform

    akroform = akroform.get_object()
    daftar_bidang = akroform.get("/Fields")
    if daftar_bidang is None:
        akroform[NameObject("/Fields")] = ArrayObject([rujukan_bidang])
    else:
        daftar_bidang.append(rujukan_bidang)

    if "/DR" not in akroform:
        sumber_daya = DictionaryObject()
        sumber_daya[NameObject("/Font")] = DictionaryObject(
            {
                NameObject("/Helv"): DictionaryObject(
                    {
                        NameObject("/Type"): NameObject("/Font"),
                        NameObject("/Subtype"): NameObject("/Type1"),
                        NameObject("/BaseFont"): NameObject("/Helvetica"),
                    }
                )
            }
        )
        akroform[NameObject("/DR")] = sumber_daya

    akroform[NameObject("/NeedAppearances")] = BooleanObject(True)

    akar_berkas, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    tujuan = konteks.direktori_keluaran / f"{akar_berkas}-berformulir.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))

    konteks.laporkan(96, f"Kolom '{nama_kolom}' ditambahkan pada halaman {nomor_halaman}")
