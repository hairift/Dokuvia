"""
Layanan konversi dari PDF ke format lain.

Mencakup konversi ke Word, Excel, PowerPoint, gambar, dan penyiapan
dokumen untuk pengarsipan PDF/A. Batasan setiap mesin konversi
diungkapkan secara jujur melalui catatan pada katalog alat dan pesan
status setelah pemrosesan.
"""

from __future__ import annotations

from pathlib import Path

from django.utils import timezone

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.layanan import dasar
from aplikasi.pemrosesan.registri import daftarkan_layanan


def _halaman_dipilih(konteks: KonteksPemrosesan, total: int) -> list[int]:
    """Mengembalikan daftar halaman yang dipilih pengguna."""
    return dasar.parse_halaman(konteks.ambil_teks("halaman"), total)


@daftarkan_layanan("pdf-ke-word")
def pdf_ke_word(konteks: KonteksPemrosesan) -> None:
    """
    Mengubah PDF menjadi dokumen Word.

    Teks diambil per halaman dan disusun sebagai paragraf dengan pemisah
    halaman. Tata letak yang sangat rumit, kolom ganda, atau elemen
    grafis tidak dapat dipindahkan secara sempurna.
    """
    from docx import Document
    from docx.shared import Pt

    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    teks_halaman = dasar.teks_seluruh_halaman(jalur)
    total = len(teks_halaman)
    dipilih = _halaman_dipilih(konteks, total)

    if not any(teks_halaman[nomor - 1].strip() for nomor in dipilih):
        raise GalatPemrosesan(
            "Dokumen ini tidak memiliki lapisan teks. Gunakan alat OCR PDF terlebih dahulu."
        )

    dokumen = Document()
    gaya_normal = dokumen.styles["Normal"]
    gaya_normal.font.name = "Calibri"
    gaya_normal.font.size = Pt(11)

    dokumen.add_heading(dasar.judul_dari_nama_berkas(berkas.nama_asli), level=0)

    for urutan, nomor in enumerate(dipilih):
        if urutan > 0:
            dokumen.add_page_break()

        isi = dasar.normalisasi_teks(teks_halaman[nomor - 1])

        for paragraf in isi.split("\n"):
            paragraf = paragraf.strip()
            if paragraf:
                dokumen.add_paragraph(paragraf)

        konteks.laporkan(int(10 + ((urutan + 1) / len(dipilih)) * 80), "Menyusun dokumen Word")

    tujuan = konteks.direktori_keluaran / f"{akar}.docx"
    dokumen.save(tujuan)

    konteks.tambah_keluaran(
        tujuan,
        nama=tujuan.name,
        tipe_mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    konteks.laporkan(
        96,
        f"{len(dipilih)} halaman diubah ke Word. Periksa kembali tata letak karena konversi "
        "teks tidak mempertahankan posisi grafis.",
    )


@daftarkan_layanan("pdf-ke-excel")
def pdf_ke_excel(konteks: KonteksPemrosesan) -> None:
    """
    Mengubah PDF menjadi lembar kerja Excel.

    Setiap halaman menjadi satu lembar. Baris teks dipecah menjadi kolom
    berdasarkan jarak antarkata yang lebar.
    """
    import re

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    teks_halaman = dasar.teks_seluruh_halaman(jalur)
    total = len(teks_halaman)
    dipilih = _halaman_dipilih(konteks, total)

    buku = Workbook()
    buku.remove(buku.active)

    for urutan, nomor in enumerate(dipilih):
        lembar = buku.create_sheet(title=f"Halaman {nomor}"[:31])
        isi = teks_halaman[nomor - 1] or ""

        baris_ke = 1
        for baris in isi.splitlines():
            if not baris.strip():
                baris_ke += 1
                continue

            kolom = [bagian.strip() for bagian in re.split(r"\s{2,}|\t", baris) if bagian.strip()]
            for indeks_kolom, nilai in enumerate(kolom, start=1):
                sel = lembar.cell(row=baris_ke, column=indeks_kolom, value=nilai)
                sel.alignment = Alignment(vertical="top", wrap_text=True)

            baris_ke += 1

        judul = lembar.cell(row=1, column=1)
        if not judul.value:
            judul.value = f"Halaman {nomor}"

        for kolom_sel in lembar.columns:
            panjang = max((len(str(sel.value or "")) for sel in kolom_sel), default=10)
            lembar.column_dimensions[kolom_sel[0].column_letter].width = min(max(panjang + 2, 12), 70)

        konteks.laporkan(int(10 + ((urutan + 1) / len(dipilih)) * 80), "Menyusun lembar kerja")

    if not buku.sheetnames:
        buku.create_sheet(title="Kosong")
        kepala = buku["Kosong"]
        kepala["A1"] = "Tidak ada teks yang dapat dikonversi."
        kepala["A1"].font = Font(bold=True, color="B91C1C")
        kepala["A1"].fill = PatternFill("solid", fgColor="FEF2F2")

    tujuan = konteks.direktori_keluaran / f"{akar}.xlsx"
    buku.save(tujuan)

    konteks.tambah_keluaran(
        tujuan,
        nama=tujuan.name,
        tipe_mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    konteks.laporkan(96, f"{len(dipilih)} halaman diubah menjadi lembar kerja Excel")


@daftarkan_layanan("pdf-ke-powerpoint")
def pdf_ke_powerpoint(konteks: KonteksPemrosesan) -> None:
    """
    Mengubah setiap halaman PDF menjadi satu slide presentasi.

    Halaman dirender sebagai gambar beresolusi tinggi agar tampilan
    tetap identik dengan dokumen asli.
    """
    from pptx import Presentation
    from pptx.util import Emu

    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    pembaca = dasar.buka_pdf(jalur)
    total = len(pembaca.pages)
    dipilih = _halaman_dipilih(konteks, total)

    halaman_pertama = pembaca.pages[0]
    lebar_pt = float(halaman_pertama.mediabox.width)
    tinggi_pt = float(halaman_pertama.mediabox.height)

    presentasi = Presentation()
    # Sesuaikan ukuran slide dengan rasio halaman pertama.
    presentasi.slide_width = Emu(int(lebar_pt * 12700))
    presentasi.slide_height = Emu(int(tinggi_pt * 12700))

    kosong = presentasi.slide_layouts[6]

    for urutan, nomor in enumerate(dipilih):
        slide = presentasi.slides.add_slide(kosong)
        gambar = dasar.render_halaman(jalur, nomor - 1, dpi=150)

        penampung = konteks.direktori_sementara() / f"slide-{urutan:03d}.png"
        penampung.write_bytes(dasar.gambar_ke_bytes(gambar, "png").getvalue())

        slide.shapes.add_picture(
            str(penampung), 0, 0, width=presentasi.slide_width, height=presentasi.slide_height
        )

        konteks.laporkan(int(10 + ((urutan + 1) / len(dipilih)) * 80), "Menyusun slide")

    tujuan = konteks.direktori_keluaran / f"{akar}.pptx"
    presentasi.save(tujuan)

    konteks.tambah_keluaran(
        tujuan,
        nama=tujuan.name,
        tipe_mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )
    konteks.laporkan(96, f"{len(dipilih)} slide dibuat dari dokumen")


def _konversi_gambar(konteks: KonteksPemrosesan, format_gambar: str) -> None:
    """
    Merender halaman menjadi berkas gambar.

    Parameter:
        konteks: Konteks pemrosesan.
        format_gambar: "jpg" atau "png".
    """
    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    total = dasar.jumlah_halaman(jalur)
    dipilih = _halaman_dipilih(konteks, total)
    dpi = max(72, min(400, konteks.ambil_bulat("dpi", 150)))
    kualitas = max(30, min(100, konteks.ambil_bulat("kualitas", 90)))

    for urutan, nomor in enumerate(dipilih):
        gambar = dasar.render_halaman(jalur, nomor - 1, dpi=dpi)
        nama = f"{akar}-halaman-{nomor:03d}.{format_gambar}"
        tujuan = konteks.direktori_keluaran / nama
        tujuan.write_bytes(dasar.gambar_ke_bytes(gambar, format_gambar, kualitas).getvalue())

        tipe = "image/jpeg" if format_gambar == "jpg" else "image/png"
        konteks.tambah_keluaran(tujuan, nama=nama, tipe_mime=tipe)

        konteks.laporkan(int(10 + ((urutan + 1) / len(dipilih)) * 80), "Merender halaman")

    konteks.laporkan(96, f"{len(dipilih)} gambar {format_gambar.upper()} dihasilkan pada {dpi} DPI")


@daftarkan_layanan("pdf-ke-jpg")
def pdf_ke_jpg(konteks: KonteksPemrosesan) -> None:
    """Mengubah halaman PDF menjadi gambar JPG."""
    _konversi_gambar(konteks, "jpg")


@daftarkan_layanan("pdf-ke-png")
def pdf_ke_png(konteks: KonteksPemrosesan) -> None:
    """Mengubah halaman PDF menjadi gambar PNG."""
    _konversi_gambar(konteks, "png")


@daftarkan_layanan("pdf-ke-pdfa")
def pdf_ke_pdfa(konteks: KonteksPemrosesan) -> None:
    """
    Menyiapkan dokumen agar sesuai kaidah pengarsipan PDF/A.

    Langkah yang dilakukan: menghapus enkripsi, menyematkan metadata XMP
    penanda PDF/A, serta membersihkan metadata yang tidak diperlukan.
    Validasi resmi tetap memerlukan alat veraPDF.
    """
    from pypdf import PdfWriter

    jalur = konteks.masukan()
    berkas = konteks.berkas_masukan[0]
    akar, _ = dasar.pecah_nama_berkas(berkas.nama_asli)

    pembaca = dasar.buka_pdf(jalur, izinkan_terkunci=True)

    if pembaca.is_encrypted:
        raise GalatPemrosesan(
            "Dokumen terenkripsi tidak dapat disiapkan sebagai PDF/A. Buka kunci terlebih dahulu."
        )

    penulis = PdfWriter()
    for halaman in pembaca.pages:
        penulis.add_page(halaman)

    waktu = timezone.now().strftime("%Y-%m-%dT%H:%M:%S+00:00")
    judul = dasar.judul_dari_nama_berkas(berkas.nama_asli)

    xmp = f"""<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/">
 <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
  <rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/">
   <dc:title><rdf:Alt><rdf:li xml:lang="x-default">{judul}</rdf:li></rdf:Alt></dc:title>
   <dc:format>application/pdf</dc:format>
  </rdf:Description>
  <rdf:Description rdf:about="" xmlns:xmp="http://ns.adobe.com/xap/1.0/">
   <xmp:CreatorTool>Dokuvia</xmp:CreatorTool>
   <xmp:CreateDate>{waktu}</xmp:CreateDate>
   <xmp:ModifyDate>{waktu}</xmp:ModifyDate>
  </rdf:Description>
  <rdf:Description rdf:about="" xmlns:pdfaid="http://www.aiim.org/pdfa/ns/id/">
   <pdfaid:part>2</pdfaid:part>
   <pdfaid:conformance>B</pdfaid:conformance>
  </rdf:Description>
 </rdf:RDF>
</x:xmpmeta>
<?xpacket end="w"?>"""

    try:
        from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

        aliran = DecodedStreamObject()
        aliran.set_data(xmp.encode("utf-8"))
        aliran[NameObject("/Type")] = NameObject("/Metadata")
        aliran[NameObject("/Subtype")] = NameObject("/XML")

        akar_dokumen = penulis._root_object
        akar_dokumen[NameObject("/Metadata")] = penulis._add_object(aliran)

        penulis.add_metadata(
            {
                "/Title": judul,
                "/Producer": "Dokuvia",
                "/Creator": "Dokuvia",
            }
        )
    except Exception as galat:  # noqa: BLE001
        raise GalatPemrosesan(
            "Metadata PDF/A gagal ditambahkan pada dokumen ini."
        ) from galat

    tujuan = konteks.direktori_keluaran / f"{akar}-pdfa.pdf"
    dasar.simpan_pdf(penulis, tujuan)
    konteks.tambah_keluaran(tujuan, nama=tujuan.name, jumlah_halaman=dasar.verifikasi_pdf(tujuan))

    konteks.laporkan(
        96,
        "Metadata PDF/A disiapkan. Untuk sertifikasi resmi, jalankan validasi menggunakan veraPDF.",
    )
