"""
Layanan pengelolaan halaman PDF.

Mencakup penggabungan, pemisahan, penyusunan ulang, penghapusan,
ekstraksi, pemutaran, duplikasi, penambahan halaman kosong, dan
pembalikan urutan halaman.
"""

from __future__ import annotations

import io
from pathlib import Path

from pypdf import PageObject, PdfReader, PdfWriter
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas as kanvas_reportlab

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.registri import daftarkan_layanan


def _tulis_hasil(konteks: KonteksPemrosesan, penulis: PdfWriter, nama: str) -> Path:
    """Menyimpan penulis ke berkas hasil dan mendaftarkannya pada konteks."""
    tujuan = konteks.direktori_keluaran / dasar.nama_berkas_aman(nama, "hasil.pdf")
    dasar.simpan_pdf(penulis, tujuan)
    total = dasar.verifikasi_pdf(tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=total)
    return tujuan


def _halaman_judul(daftar: list[tuple[str, int, int]], lebar: float, tinggi: float) -> PageObject:
    """
    Membuat halaman daftar isi untuk dokumen gabungan.

    Parameter:
        daftar: Pasangan nama berkas, halaman awal, dan jumlah halaman.
        lebar: Lebar halaman dalam poin.
        tinggi: Tinggi halaman dalam poin.
    """
    penampung = io.BytesIO()
    lapisan = kanvas_reportlab.Canvas(penampung, pagesize=(lebar, tinggi))
    lapisan.setTitle("Daftar Isi")
    lapisan.setFont("Helvetica-Bold", 18)
    lapisan.drawString(56, tinggi - 80, "Daftar Isi")

    lapisan.setStrokeColor(HexColor("#E2E8F0"))
    lapisan.line(56, tinggi - 96, lebar - 56, tinggi - 96)

    posisi_y = tinggi - 130
    lapisan.setFont("Helvetica", 11)

    for indeks, (nama, halaman_awal, jumlah) in enumerate(daftar, start=1):
        if posisi_y < 70:
            lapisan.showPage()
            lapisan.setFont("Helvetica", 11)
            posisi_y = tinggi - 80

        teks_nama = nama if len(nama) <= 60 else nama[:57] + "..."
        lapisan.drawString(56, posisi_y, f"{indeks}. {teks_nama}")
        lapisan.drawRightString(lebar - 56, posisi_y, f"Hal. {halaman_awal} ({jumlah} halaman)")
        posisi_y -= 22

    lapisan.showPage()
    lapisan.save()
    penampung.seek(0)

    return PdfReader(penampung).pages[0]


def _halaman_kosong(lebar: float, tinggi: float) -> PageObject:
    """Membuat halaman kosong berukuran tertentu."""
    return PageObject.create_blank_page(width=lebar, height=tinggi)


@daftarkan_layanan("gabung-pdf")
def gabungkan_pdf(konteks: KonteksPemrosesan) -> None:
    """
    Menggabungkan beberapa dokumen PDF menjadi satu berkas.

    Parameter formulir:
        tambah_pemisah: Menyisipkan halaman kosong antar dokumen.
        daftar_isi: Menambahkan halaman daftar isi di awal dokumen.
    """
    daftar_jalur = konteks.jalur_masukan
    if len(daftar_jalur) < 2:
        raise GalatPemrosesan("Penggabungan membutuhkan minimal dua dokumen PDF.")

    tambah_pemisah = konteks.ambil_boolean("tambah_pemisah")
    buat_daftar_isi = konteks.ambil_boolean("daftar_isi")

    penulis = PdfWriter()
    ringkasan: list[tuple[str, int, int]] = []
    nomor_halaman = 1
    total_berkas = len(daftar_jalur)

    for indeks, jalur in enumerate(daftar_jalur):
        konteks.laporkan(
            int(5 + (indeks / total_berkas) * 80),
            f"Menggabungkan {konteks.nama_masukan[indeks]}",
        )

        pembaca = dasar.buka_pdf(jalur)
        jumlah = len(pembaca.pages)
        ringkasan.append((konteks.nama_masukan[indeks], nomor_halaman, jumlah))

        for halaman in pembaca.pages:
            penulis.add_page(halaman)

        nomor_halaman += jumlah

        # Halaman pemisah tidak dihitung sebagai bagian dokumen mana pun.
        if tambah_pemisah and indeks < total_berkas - 1:
            halaman_terakhir = pembaca.pages[-1]
            penulis.add_page(
                _halaman_kosong(
                    float(halaman_terakhir.mediabox.width),
                    float(halaman_terakhir.mediabox.height),
                )
            )
            nomor_halaman += 1

    if buat_daftar_isi:
        konteks.laporkan(88, "Menyiapkan halaman daftar isi")
        halaman_pertama = penulis.pages[0]
        lebar = float(halaman_pertama.mediabox.width)
        tinggi = float(halaman_pertama.mediabox.height)

        # Nomor halaman bergeser satu karena halaman daftar isi ditambahkan di depan.
        ringkasan_bergeser = [
            (nama, halaman + 1, jumlah) for nama, halaman, jumlah in ringkasan
        ]
        halaman_daftar = _halaman_judul(ringkasan_bergeser, lebar, tinggi)
        penulis.insert_page(halaman_daftar, 0)

    konteks.laporkan(95, "Menyimpan dokumen gabungan")
    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    _tulis_hasil(konteks, penulis, f"{akar}-gabungan.pdf")


@daftarkan_layanan("pisah-pdf")
def pisahkan_pdf(konteks: KonteksPemrosesan) -> None:
    """
    Memisahkan dokumen menjadi beberapa berkas.

    Parameter formulir:
        mode: Cara pemisahan (setiap_halaman, setiap_n, rentang, ukuran).
        jumlah_per_berkas: Jumlah halaman per berkas pada mode setiap_n.
        rentang: Daftar rentang pada mode rentang.
        ukuran_maks: Batas ukuran pada mode ukuran.
        gabung_zip: Membungkus hasil dalam satu berkas ZIP.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)
    mode = konteks.ambil_pilihan("mode", "setiap_halaman")
    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])

    kelompok: list[list[int]] = []

    if mode == "setiap_halaman":
        kelompok = [[nomor] for nomor in range(1, total + 1)]

    elif mode == "setiap_n":
        per_berkas = max(1, konteks.ambil_bulat("jumlah_per_berkas", 2))
        kelompok = [
            list(range(mulai, min(mulai + per_berkas, total + 1)))
            for mulai in range(1, total + 1, per_berkas)
        ]

    elif mode == "rentang":
        baris = [
            baris.strip()
            for baris in (konteks.ambil_teks("rentang") or "").splitlines()
            if baris.strip()
        ]
        if not baris:
            raise GalatPemrosesan("Isi minimal satu rentang halaman, misalnya 1-3.")
        for nomor_baris, teks_rentang in enumerate(baris, start=1):
            kelompok.append(dasar.parse_halaman(teks_rentang, total))

    elif mode == "ukuran":
        kelompok = _kelompokkan_berdasarkan_ukuran(
            jalur, total, konteks.ambil_angka("ukuran_maks", 5) * 1024 * 1024
        )

    else:
        raise GalatPemrosesan("Mode pemisahan tidak dikenali.")

    jumlah_kelompok = len(kelompok)

    for indeks, halaman_kelompok in enumerate(kelompok, start=1):
        konteks.laporkan(
            int(5 + (indeks / max(jumlah_kelompok, 1)) * 85),
            f"Membuat berkas bagian {indeks} dari {jumlah_kelompok}",
        )
        penulis = PdfWriter()
        for nomor in halaman_kelompok:
            penulis.add_page(pembaca.pages[nomor - 1])

        tujuan = konteks.direktori_keluaran / f"{akar}-bagian-{indeks:02d}.pdf"
        dasar.simpan_pdf(penulis, tujuan)
        jumlah = dasar.verifikasi_pdf(tujuan)
        konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=jumlah)

    konteks.laporkan(95, "Pemisahan selesai")


def _kelompokkan_berdasarkan_ukuran(jalur: Path, total: int, batas_byte: int) -> list[list[int]]:
    """
    Mengelompokkan halaman agar setiap berkas tidak melebihi batas ukuran.

    Untuk dokumen besar, ukuran rata-rata per halaman dipakai sebagai
    perkiraan agar pemrosesan tetap cepat.
    """
    if total > 150:
        ukuran_total = Path(jalur).stat().st_size
        rata_rata = max(ukuran_total / max(total, 1), 1)
        per_berkas = max(1, int(batas_byte / rata_rata))
        return [
            list(range(mulai, min(mulai + per_berkas, total + 1)))
            for mulai in range(1, total + 1, per_berkas)
        ]

    pembaca = dasar.buka_pdf(jalur)
    kelompok: list[list[int]] = []
    saat_ini: list[int] = []

    for nomor in range(1, total + 1):
        penulis_uji = PdfWriter()
        for halaman_nomor in saat_ini + [nomor]:
            penulis_uji.add_page(pembaca.pages[halaman_nomor - 1])

        penampung = io.BytesIO()
        penulis_uji.write(penampung)

        if penampung.tell() > batas_byte and saat_ini:
            kelompok.append(saat_ini)
            saat_ini = [nomor]
        else:
            saat_ini.append(nomor)

    if saat_ini:
        kelompok.append(saat_ini)

    return kelompok


@daftarkan_layanan("atur-halaman")
def atur_halaman(konteks: KonteksPemrosesan) -> None:
    """
    Menyusun ulang urutan halaman sesuai pola yang diberikan.

    Parameter formulir:
        urutan: Pola urutan halaman, misalnya "3,1,2".
        hapus_sisa: Menghapus halaman yang tidak disebut pada pola.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)
    pola = konteks.ambil_teks("urutan")

    if pola:
        urutan = dasar.parse_urutan(pola, total)
    else:
        urutan = list(range(1, total + 1))

    if konteks.ambil_boolean("hapus_sisa"):
        urutan = [nomor for nomor in urutan if nomor in set(urutan)]

    penulis = PdfWriter()
    for indeks, nomor in enumerate(urutan, start=1):
        if indeks % 20 == 0:
            konteks.laporkan(int(10 + (indeks / len(urutan)) * 80), "Menyusun halaman")
        penulis.add_page(pembaca.pages[nomor - 1])

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    _tulis_hasil(konteks, penulis, f"{akar}-tersusun.pdf")


@daftarkan_layanan("hapus-halaman")
def hapus_halaman(konteks: KonteksPemrosesan) -> None:
    """Menghapus halaman tertentu dari dokumen."""
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)
    dibuang = set(dasar.parse_halaman(konteks.ambil_teks("halaman"), total))

    if len(dibuang) >= total:
        raise GalatPemrosesan("Semua halaman dipilih untuk dihapus. Sisakan minimal satu halaman.")

    penulis = PdfWriter()
    for nomor in range(1, total + 1):
        if nomor not in dibuang:
            penulis.add_page(pembaca.pages[nomor - 1])

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    _tulis_hasil(konteks, penulis, f"{akar}-tanpa-halaman.pdf")


@daftarkan_layanan("ekstrak-halaman")
def ekstrak_halaman(konteks: KonteksPemrosesan) -> None:
    """
    Mengambil halaman tertentu menjadi dokumen baru.

    Parameter formulir:
        halaman: Rentang halaman yang diambil.
        pisah_tiap_halaman: Menyimpan setiap halaman sebagai berkas terpisah.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)
    dipilih = dasar.parse_halaman(konteks.ambil_teks("halaman", "1"), total)
    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])

    if konteks.ambil_boolean("pisah_tiap_halaman"):
        for indeks, nomor in enumerate(dipilih, start=1):
            penulis = PdfWriter()
            penulis.add_page(pembaca.pages[nomor - 1])
            tujuan = konteks.direktori_keluaran / f"{akar}-halaman-{nomor:03d}.pdf"
            dasar.simpan_pdf(penulis, tujuan)
            konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=1)
            konteks.laporkan(int(5 + (indeks / len(dipilih)) * 85), "Mengekstrak halaman")
        return

    penulis = PdfWriter()
    for nomor in dipilih:
        penulis.add_page(pembaca.pages[nomor - 1])

    _tulis_hasil(konteks, penulis, f"{akar}-ekstrak.pdf")


@daftarkan_layanan("rentang-halaman")
def ambil_rentang_halaman(konteks: KonteksPemrosesan) -> None:
    """Mengambil satu rentang halaman berurutan."""
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    awal = konteks.ambil_bulat("halaman_awal", 1)
    akhir = konteks.ambil_bulat("halaman_akhir", total)

    if awal < 1 or akhir > total or awal > akhir:
        raise GalatPemrosesan(
            f"Rentang tidak valid. Masukkan angka antara 1 dan {total} dengan awal tidak melebihi akhir."
        )

    penulis = PdfWriter()
    for nomor in range(awal, akhir + 1):
        penulis.add_page(pembaca.pages[nomor - 1])

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    _tulis_hasil(konteks, penulis, f"{akar}-halaman-{awal}-{akhir}.pdf")


@daftarkan_layanan("putar-halaman")
def putar_halaman(konteks: KonteksPemrosesan) -> None:
    """
    Memutar halaman sebesar sudut tertentu.

    Parameter formulir:
        sudut: Nilai putaran dalam derajat (90, 180, 270).
        halaman: Halaman yang diputar.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    sudut = konteks.ambil_bulat("sudut", 90)
    if sudut not in {90, 180, 270}:
        raise GalatPemrosesan("Sudut putaran harus 90, 180, atau 270 derajat.")

    dipilih = set(dasar.parse_halaman(konteks.ambil_teks("halaman"), total))

    penulis = PdfWriter()
    for nomor in range(1, total + 1):
        halaman = pembaca.pages[nomor - 1]
        if nomor in dipilih:
            halaman = halaman.rotate(sudut)
        penulis.add_page(halaman)

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    _tulis_hasil(konteks, penulis, f"{akar}-diputar.pdf")


@daftarkan_layanan("susun-ulang-halaman")
def susun_ulang_halaman(konteks: KonteksPemrosesan) -> None:
    """Menyusun ulang halaman termasuk pengulangan halaman tertentu."""
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    pola = konteks.ambil_teks("urutan")
    if not pola:
        raise GalatPemrosesan("Isi pola urutan halaman, misalnya 1,2,3.")

    urutan = dasar.parse_urutan(pola, total)

    penulis = PdfWriter()
    for nomor in urutan:
        penulis.add_page(pembaca.pages[nomor - 1])

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    _tulis_hasil(konteks, penulis, f"{akar}-pola-baru.pdf")


@daftarkan_layanan("duplikat-halaman")
def duplikat_halaman(konteks: KonteksPemrosesan) -> None:
    """Menggandakan halaman tertentu tepat setelah halaman aslinya."""
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    dipilih = set(dasar.parse_halaman(konteks.ambil_teks("halaman"), total))
    salinan = max(1, konteks.ambil_bulat("jumlah_salinan", 1))

    penulis = PdfWriter()
    for nomor in range(1, total + 1):
        penulis.add_page(pembaca.pages[nomor - 1])
        if nomor in dipilih:
            for _ in range(salinan):
                penulis.add_page(pembaca.pages[nomor - 1])

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    _tulis_hasil(konteks, penulis, f"{akar}-duplikat.pdf")


@daftarkan_layanan("halaman-kosong")
def tambah_halaman_kosong(konteks: KonteksPemrosesan) -> None:
    """
    Menyisipkan halaman kosong pada posisi tertentu.

    Parameter formulir:
        posisi_sisip: Nomor halaman setelah halaman ini. Nilai 0 berarti di awal.
        jumlah: Jumlah halaman kosong yang disisipkan.
        ukuran: Ukuran halaman baru.
    """
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    posisi = max(0, min(konteks.ambil_bulat("posisi_sisip", 0), total))
    jumlah = max(1, min(konteks.ambil_bulat("jumlah", 1), 50))
    pilihan_ukuran = konteks.ambil_pilihan("ukuran", "mengikuti")

    halaman_acuan = pembaca.pages[posisi - 1] if posisi > 0 else pembaca.pages[0]
    if pilihan_ukuran in dasar.UKURAN_KERTAS:
        lebar, tinggi = dasar.ukuran_kertas(pilihan_ukuran)
    else:
        lebar = float(halaman_acuan.mediabox.width)
        tinggi = float(halaman_acuan.mediabox.height)

    penulis = PdfWriter()
    for nomor in range(1, total + 1):
        if nomor == posisi + 1:
            for _ in range(jumlah):
                penulis.add_page(_halaman_kosong(lebar, tinggi))
        penulis.add_page(pembaca.pages[nomor - 1])

    if posisi == 0:
        for _ in range(jumlah):
            penulis.insert_page(_halaman_kosong(lebar, tinggi), 0)

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    _tulis_hasil(konteks, penulis, f"{akar}-dengan-halaman-kosong.pdf")


@daftarkan_layanan("balik-urutan")
def balik_urutan(konteks: KonteksPemrosesan) -> None:
    """Membalik urutan seluruh halaman dokumen."""
    jalur = konteks.masukan()
    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)

    penulis = PdfWriter()
    for nomor in range(total, 0, -1):
        penulis.add_page(pembaca.pages[nomor - 1])

    akar, _ = dasar.pecah_nama_berkas(konteks.nama_masukan[0])
    _tulis_hasil(konteks, penulis, f"{akar}-terbalik.pdf")
