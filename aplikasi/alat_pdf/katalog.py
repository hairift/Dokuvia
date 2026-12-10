"""
Katalog lengkap alat Dokuvia.

Setiap alat dideklarasikan di sini sebagai data. Fungsi layanannya
didaftarkan pada modul di aplikasi terkait menggunakan penanda
daftarkan_layanan. Pemisahan ini membuat katalog mudah ditinjau,
diuji, dan ditampilkan pada antarmuka tanpa menyentuh logika pemrosesan.
"""

from __future__ import annotations

from aplikasi.pemrosesan.registri import Alat, Parameter, daftarkan_alat

# ---------------------------------------------------------------------------
# Parameter yang sering dipakai ulang
# ---------------------------------------------------------------------------

P_HALAMAN = Parameter(
    nama="halaman",
    label="Halaman yang dipilih",
    jenis="rentang",
    bawaan="",
    bantuan="Gunakan format 1-3,5,8. Kosongkan untuk seluruh halaman.",
)

P_POSISI = Parameter(
    nama="posisi",
    label="Posisi",
    jenis="pilihan",
    bawaan="tengah",
    pilihan=(
        ("kiri_atas", "Kiri atas"),
        ("tengah_atas", "Tengah atas"),
        ("kanan_atas", "Kanan atas"),
        ("kiri", "Kiri tengah"),
        ("tengah", "Tengah"),
        ("kanan", "Kanan tengah"),
        ("kiri_bawah", "Kiri bawah"),
        ("tengah_bawah", "Tengah bawah"),
        ("kanan_bawah", "Kanan bawah"),
    ),
)

P_WARNA = Parameter(
    nama="warna",
    label="Warna",
    jenis="warna",
    bawaan="#3B82F6",
)

P_OPASITAS = Parameter(
    nama="opasitas",
    label="Opasitas",
    jenis="angka",
    bawaan=100,
    minimum=5,
    maksimum=100,
    satuan="%",
)

P_UKURAN_FONT = Parameter(
    nama="ukuran_font",
    label="Ukuran huruf",
    jenis="angka",
    bawaan=14,
    minimum=6,
    maksimum=96,
    satuan="pt",
)

# ---------------------------------------------------------------------------
# A. Atur halaman
# ---------------------------------------------------------------------------

daftarkan_alat(
    Alat(
        kode="gabung-pdf",
        nama="Gabungkan PDF",
        ringkasan="Satukan beberapa dokumen PDF menjadi satu berkas yang rapi.",
        kategori="atur",
        ikon="merge",
        masukan=("pdf",),
        minimal_berkas=2,
        maksimal_berkas=30,
        unggulan=True,
        kata_kunci="merge combine satukan gabung",
        parameter=(
            Parameter(
                nama="tambah_pemisah",
                label="Tambahkan halaman pemisah",
                jenis="boolean",
                bawaan=False,
                bantuan="Menyisipkan halaman kosong di antara setiap dokumen.",
            ),
            Parameter(
                nama="daftar_isi",
                label="Buat halaman daftar isi",
                jenis="boolean",
                bawaan=False,
                bantuan="Menambahkan halaman berisi nama berkas dan nomor halamannya.",
            ),
        ),
        catatan="Urutan berkas mengikuti urutan unggahan dan dapat diubah sebelum diproses.",
    )
)

daftarkan_alat(
    Alat(
        kode="pisah-pdf",
        nama="Pisahkan PDF",
        ringkasan="Pecah satu dokumen menjadi beberapa berkas berdasarkan halaman.",
        kategori="atur",
        ikon="scissors",
        masukan=("pdf",),
        unggulan=True,
        kata_kunci="split pecah bagi",
        hasil_banyak=True,
        parameter=(
            Parameter(
                nama="mode",
                label="Cara pemisahan",
                jenis="pilihan",
                bawaan="setiap_halaman",
                pilihan=(
                    ("setiap_halaman", "Satu berkas per halaman"),
                    ("setiap_n", "Setiap N halaman"),
                    ("rentang", "Berdasarkan rentang tertentu"),
                    ("ukuran", "Berdasarkan ukuran maksimum"),
                ),
            ),
            Parameter(
                nama="jumlah_per_berkas",
                label="Jumlah halaman per berkas",
                jenis="angka",
                bawaan=2,
                minimum=1,
                maksimum=500,
                bergantung_pada="mode=setiap_n",
            ),
            Parameter(
                nama="rentang",
                label="Daftar rentang",
                jenis="teks_panjang",
                bawaan="",
                bantuan="Satu rentang per baris, contoh: 1-3 lalu 4-6.",
                bergantung_pada="mode=rentang",
            ),
            Parameter(
                nama="ukuran_maks",
                label="Ukuran maksimum per berkas",
                jenis="angka",
                bawaan=5,
                minimum=1,
                maksimum=100,
                satuan="MB",
                bergantung_pada="mode=ukuran",
            ),
            Parameter(
                nama="gabung_zip",
                label="Bungkus hasil dalam ZIP",
                jenis="boolean",
                bawaan=True,
            ),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="atur-halaman",
        nama="Atur Halaman",
        ringkasan="Susun ulang urutan halaman dengan pratinjau visual.",
        kategori="atur",
        ikon="layout-grid",
        masukan=("pdf",),
        unggulan=True,
        kata_kunci="organize rearrange urut susun",
        parameter=(
            Parameter(
                nama="urutan",
                label="Urutan halaman baru",
                jenis="teks",
                bawaan="",
                bantuan="Contoh: 3,1,2,5,4. Kosongkan untuk mempertahankan urutan.",
            ),
            Parameter(
                nama="hapus_sisa",
                label="Hapus halaman yang tidak disebut",
                jenis="boolean",
                bawaan=False,
            ),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="hapus-halaman",
        nama="Hapus Halaman",
        ringkasan="Buang halaman yang tidak diperlukan dari dokumen.",
        kategori="atur",
        ikon="trash-2",
        masukan=("pdf",),
        kata_kunci="delete remove buang",
        parameter=(P_HALAMAN,),
    )
)

daftarkan_alat(
    Alat(
        kode="ekstrak-halaman",
        nama="Ekstrak Halaman",
        ringkasan="Ambil halaman tertentu menjadi dokumen baru.",
        kategori="atur",
        ikon="file-output",
        masukan=("pdf",),
        kata_kunci="extract ambil",
        parameter=(
            Parameter(
                nama="halaman",
                label="Halaman yang diambil",
                jenis="rentang",
                bawaan="1",
                wajib=True,
                bantuan="Contoh: 1-3,7. Hanya halaman ini yang disalin.",
            ),
            Parameter(
                nama="pisah_tiap_halaman",
                label="Simpan setiap halaman sebagai berkas terpisah",
                jenis="boolean",
                bawaan=False,
            ),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="rentang-halaman",
        nama="Ambil Rentang Halaman",
        ringkasan="Salin satu rentang halaman berurutan ke dokumen baru.",
        kategori="atur",
        ikon="between-horizontal-start",
        masukan=("pdf",),
        kata_kunci="range rentang",
        parameter=(
            Parameter(
                nama="halaman_awal",
                label="Halaman awal",
                jenis="angka",
                bawaan=1,
                minimum=1,
                wajib=True,
            ),
            Parameter(
                nama="halaman_akhir",
                label="Halaman akhir",
                jenis="angka",
                bawaan=1,
                minimum=1,
                wajib=True,
            ),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="putar-halaman",
        nama="Putar Halaman",
        ringkasan="Putar seluruh atau sebagian halaman sebesar 90, 180, atau 270 derajat.",
        kategori="atur",
        ikon="rotate-cw",
        masukan=("pdf",),
        unggulan=True,
        kata_kunci="rotate putar",
        parameter=(
            Parameter(
                nama="sudut",
                label="Arah putaran",
                jenis="pilihan",
                bawaan="90",
                pilihan=(("90", "90 derajat searah jarum jam"), ("180", "180 derajat"), ("270", "270 derajat")),
            ),
            P_HALAMAN,
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="susun-ulang-halaman",
        nama="Susun Ulang Halaman",
        ringkasan="Tentukan urutan halaman secara manual termasuk pengulangan.",
        kategori="atur",
        ikon="arrow-up-down",
        masukan=("pdf",),
        kata_kunci="reorder susun urut",
        parameter=(
            Parameter(
                nama="urutan",
                label="Pola urutan halaman",
                jenis="teks",
                bawaan="",
                wajib=True,
                bantuan="Contoh: 1,2,2,3 menghasilkan empat halaman dengan halaman 2 diulang.",
            ),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="duplikat-halaman",
        nama="Duplikat Halaman",
        ringkasan="Gandakan halaman tertentu tepat setelah halaman aslinya.",
        kategori="atur",
        ikon="copy",
        masukan=("pdf",),
        kata_kunci="duplicate gandakan",
        parameter=(
            P_HALAMAN,
            Parameter(
                nama="jumlah_salinan",
                label="Jumlah salinan",
                jenis="angka",
                bawaan=1,
                minimum=1,
                maksimum=20,
            ),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="halaman-kosong",
        nama="Tambah Halaman Kosong",
        ringkasan="Sisipkan halaman kosong pada posisi tertentu.",
        kategori="atur",
        ikon="file-plus",
        masukan=("pdf",),
        kata_kunci="blank kosong sisip",
        parameter=(
            Parameter(
                nama="posisi_sisip",
                label="Sisipkan setelah halaman",
                jenis="angka",
                bawaan=0,
                minimum=0,
                bantuan="Nilai 0 berarti di awal dokumen.",
            ),
            Parameter(
                nama="jumlah",
                label="Jumlah halaman kosong",
                jenis="angka",
                bawaan=1,
                minimum=1,
                maksimum=50,
            ),
            Parameter(
                nama="ukuran",
                label="Ukuran halaman",
                jenis="pilihan",
                bawaan="mengikuti",
                pilihan=(
                    ("mengikuti", "Mengikuti halaman sebelumnya"),
                    ("a4", "A4"),
                    ("letter", "Letter"),
                ),
            ),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="balik-urutan",
        nama="Balik Urutan Halaman",
        ringkasan="Membalik urutan seluruh halaman dari akhir ke awal.",
        kategori="atur",
        ikon="flip-vertical-2",
        masukan=("pdf",),
        kata_kunci="reverse balik",
    )
)

daftarkan_alat(
    Alat(
        kode="potong-halaman",
        nama="Potong Halaman",
        ringkasan="Pangkas margin atau area tertentu pada setiap halaman.",
        kategori="atur",
        ikon="crop",
        masukan=("pdf",),
        kata_kunci="crop potong pangkas",
        parameter=(
            Parameter(nama="atas", label="Margin atas", jenis="angka", bawaan=0, minimum=0, satuan="pt"),
            Parameter(nama="bawah", label="Margin bawah", jenis="angka", bawaan=0, minimum=0, satuan="pt"),
            Parameter(nama="kiri", label="Margin kiri", jenis="angka", bawaan=0, minimum=0, satuan="pt"),
            Parameter(nama="kanan", label="Margin kanan", jenis="angka", bawaan=0, minimum=0, satuan="pt"),
            P_HALAMAN,
        ),
        catatan="Nilai margin dihitung dalam poin. Satu inci sama dengan 72 poin.",
    )
)

daftarkan_alat(
    Alat(
        kode="ubah-ukuran-halaman",
        nama="Ubah Ukuran Halaman",
        ringkasan="Samakan ukuran seluruh halaman ke standar tertentu.",
        kategori="atur",
        ikon="scaling",
        masukan=("pdf",),
        kata_kunci="resize ukuran",
        parameter=(
            Parameter(
                nama="ukuran",
                label="Ukuran kertas",
                jenis="pilihan",
                bawaan="a4",
                pilihan=(
                    ("a4", "A4 (210 x 297 mm)"),
                    ("letter", "Letter (216 x 279 mm)"),
                    ("legal", "Legal (216 x 356 mm)"),
                    ("a3", "A3 (297 x 420 mm)"),
                    ("a5", "A5 (148 x 210 mm)"),
                ),
            ),
            Parameter(
                nama="sesuaikan_isi",
                label="Sesuaikan isi dengan ukuran baru",
                jenis="boolean",
                bawaan=True,
                bantuan="Bila dimatikan, halaman baru hanya mengubah kotak halaman tanpa menskalakan isi.",
            ),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="ubah-orientasi",
        nama="Ubah Orientasi",
        ringkasan="Ubah orientasi halaman menjadi lanskap atau potret.",
        kategori="atur",
        ikon="rectangle-horizontal",
        masukan=("pdf",),
        kata_kunci="orientation orientasi landscape portrait",
        parameter=(
            Parameter(
                nama="orientasi",
                label="Orientasi",
                jenis="pilihan",
                bawaan="lanskap",
                pilihan=(("lanskap", "Lanskap"), ("potret", "Potret")),
            ),
        ),
    )
)

# ---------------------------------------------------------------------------
# B. Konversi
# ---------------------------------------------------------------------------

_KONVERSI_KELUAR = [
    ("pdf-ke-word", "PDF ke Word", "Ubah PDF menjadi dokumen Word yang dapat disunting.", "file-text", "docx"),
    ("pdf-ke-excel", "PDF ke Excel", "Ubah tabel dan teks PDF menjadi lembar kerja Excel.", "table", "xlsx"),
    ("pdf-ke-powerpoint", "PDF ke PowerPoint", "Ubah setiap halaman PDF menjadi slide presentasi.", "presentation", "pptx"),
    ("pdf-ke-jpg", "PDF ke JPG", "Render setiap halaman menjadi gambar JPG.", "image", "jpg"),
    ("pdf-ke-png", "PDF ke PNG", "Render setiap halaman menjadi gambar PNG transparan.", "image", "png"),
    ("pdf-ke-html", "PDF ke HTML", "Ubah isi PDF menjadi halaman HTML yang dapat dibuka peramban.", "code", "html"),
    ("pdf-ke-txt", "PDF ke Teks", "Ambil seluruh teks dari PDF menjadi berkas teks biasa.", "align-left", "txt"),
    ("pdf-ke-markdown", "PDF ke Markdown", "Ubah PDF menjadi Markdown siap dipakai pada dokumentasi.", "file-code", "md"),
    ("pdf-ke-json", "PDF ke JSON", "Ekspor struktur dokumen menjadi JSON terstruktur.", "braces", "json"),
    ("pdf-ke-pdfa", "PDF ke PDF/A", "Siapkan dokumen untuk pengarsipan jangka panjang.", "archive", "pdf"),
]

for _kode, _nama, _ringkasan, _ikon, _format in _KONVERSI_KELUAR:
    daftarkan_alat(
        Alat(
            kode=_kode,
            nama=_nama,
            ringkasan=_ringkasan,
            kategori="konversi",
            ikon=_ikon,
            masukan=("pdf",),
            unggulan=_kode in {"pdf-ke-word", "pdf-ke-jpg", "pdf-ke-excel"},
            kata_kunci=f"convert konversi {_format}",
            hasil_banyak=_kode in {"pdf-ke-jpg", "pdf-ke-png"},
            parameter=(
                Parameter(
                    nama="halaman",
                    label="Halaman",
                    jenis="rentang",
                    bawaan="",
                    bantuan="Kosongkan untuk seluruh halaman.",
                ),
                Parameter(
                    nama="kualitas",
                    label="Kualitas gambar",
                    jenis="angka",
                    bawaan=90,
                    minimum=30,
                    maksimum=100,
                    satuan="%",
                ),
                Parameter(
                    nama="dpi",
                    label="Resolusi render",
                    jenis="angka",
                    bawaan=150,
                    minimum=72,
                    maksimum=400,
                    satuan="DPI",
                ),
            ),
            catatan=(
                "Konversi mempertahankan teks dan tata letak dasar. Tata letak yang sangat kompleks "
                "dapat berubah, dan hasil tetap dapat disunting pada aplikasi pengolah kata."
                if _format in {"docx", "xlsx", "pptx"}
                else ""
            ),
        )
    )

_KONVERSI_MASUK = [
    ("word-ke-pdf", "Word ke PDF", "Ubah dokumen Word menjadi PDF siap dibagikan.", "file-text", ("word",)),
    ("excel-ke-pdf", "Excel ke PDF", "Ubah lembar kerja menjadi PDF yang rapi.", "table", ("excel",)),
    ("powerpoint-ke-pdf", "PowerPoint ke PDF", "Ubah presentasi menjadi PDF per slide.", "presentation", ("powerpoint",)),
    ("jpg-ke-pdf", "JPG ke PDF", "Susun gambar JPG menjadi satu dokumen PDF.", "image", ("gambar",)),
    ("png-ke-pdf", "PNG ke PDF", "Susun gambar PNG menjadi satu dokumen PDF.", "image", ("gambar",)),
    ("gambar-ke-pdf", "Gambar ke PDF", "Gabungkan banyak gambar menjadi PDF dengan tata letak pilihan.", "images", ("gambar",)),
    ("html-ke-pdf", "HTML ke PDF", "Cetak berkas HTML menjadi PDF.", "code", ("html",)),
    ("txt-ke-pdf", "Teks ke PDF", "Ubah berkas teks menjadi PDF yang tertata.", "align-left", ("teks",)),
    ("odf-ke-pdf", "OpenDocument ke PDF", "Ubah dokumen OpenDocument menjadi PDF.", "file-type", ("odf",)),
]

# Alat konversi yang benar-benar membutuhkan LibreOffice di server.
_BUTUH_LIBREOFFICE = {"word-ke-pdf", "excel-ke-pdf", "powerpoint-ke-pdf", "odf-ke-pdf"}

for _kode, _nama, _ringkasan, _ikon, _masukan in _KONVERSI_MASUK:
    _parameter = [
        Parameter(
            nama="ukuran",
            label="Ukuran halaman",
            jenis="pilihan",
            bawaan="a4",
            pilihan=(("a4", "A4"), ("letter", "Letter"), ("legal", "Legal"), ("a5", "A5")),
        ),
        Parameter(
            nama="orientasi",
            label="Orientasi",
            jenis="pilihan",
            bawaan="potret",
            pilihan=(("potret", "Potret"), ("lanskap", "Lanskap")),
        ),
        Parameter(nama="margin", label="Margin", jenis="angka", bawaan=40, minimum=0, maksimum=150, satuan="pt"),
    ]
    if _kode in {"gambar-ke-pdf", "jpg-ke-pdf", "png-ke-pdf"}:
        _parameter.insert(
            0,
            Parameter(
                nama="tata_letak",
                label="Tata letak gambar",
                jenis="pilihan",
                bawaan="satu_per_halaman",
                pilihan=(
                    ("satu_per_halaman", "Satu gambar per halaman"),
                    ("sesuai_gambar", "Halaman mengikuti ukuran gambar"),
                    ("grid_2x2", "Empat gambar per halaman"),
                ),
            ),
        )

    daftarkan_alat(
        Alat(
            kode=_kode,
            nama=_nama,
            ringkasan=_ringkasan,
            kategori="konversi",
            ikon=_ikon,
            masukan=_masukan,
            minimal_berkas=1,
            maksimal_berkas=50 if "gambar" in _masukan else 10,
            # Konversi dokumen kantor dan OpenDocument memerlukan LibreOffice.
            # HTML dan teks diproses langsung oleh aplikasi tanpa program luar.
            mesin=("libreoffice",) if _kode in _BUTUH_LIBREOFFICE else (),
            unggulan=_kode in {"word-ke-pdf", "gambar-ke-pdf"},
            kata_kunci="convert konversi ke pdf",
            parameter=tuple(_parameter),
        )
    )

# ---------------------------------------------------------------------------
# C. Sunting dan anotasi
# ---------------------------------------------------------------------------

daftarkan_alat(
    Alat(
        kode="tambah-teks",
        nama="Tambah Teks",
        ringkasan="Sisipkan teks baru pada halaman dokumen.",
        kategori="sunting",
        ikon="type",
        masukan=("pdf",),
        unggulan=True,
        kata_kunci="text teks tulis",
        parameter=(
            Parameter(nama="teks", label="Isi teks", jenis="teks_panjang", bawaan="", wajib=True),
            P_HALAMAN,
            P_POSISI,
            P_UKURAN_FONT,
            P_WARNA,
            Parameter(nama="x", label="Posisi X", jenis="angka", bawaan=0, minimum=0, satuan="pt", bantuan="Kosongkan untuk memakai posisi otomatis."),
            Parameter(nama="y", label="Posisi Y", jenis="angka", bawaan=0, minimum=0, satuan="pt", bantuan="Diukur dari tepi atas halaman."),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="tambah-gambar",
        nama="Tambah Gambar",
        ringkasan="Tempelkan logo atau gambar pada halaman dokumen.",
        kategori="sunting",
        ikon="image-plus",
        masukan=("pdf", "gambar"),
        minimal_berkas=2,
        maksimal_berkas=2,
        kata_kunci="image gambar logo",
        parameter=(
            P_HALAMAN,
            P_POSISI,
            Parameter(nama="lebar", label="Lebar gambar", jenis="angka", bawaan=120, minimum=10, maksimum=600, satuan="pt"),
            P_OPASITAS,
        ),
        catatan="Unggah dokumen PDF pada kolom pertama dan berkas gambar pada kolom kedua.",
    )
)

daftarkan_alat(
    Alat(
        kode="tambah-bentuk",
        nama="Tambah Bentuk",
        ringkasan="Gambar persegi, elips, atau garis pada halaman.",
        kategori="sunting",
        ikon="shapes",
        masukan=("pdf",),
        kata_kunci="shape bentuk kotak garis",
        parameter=(
            Parameter(
                nama="bentuk",
                label="Jenis bentuk",
                jenis="pilihan",
                bawaan="persegi",
                pilihan=(("persegi", "Persegi"), ("elips", "Elips"), ("garis", "Garis")),
            ),
            P_HALAMAN,
            P_POSISI,
            Parameter(nama="lebar", label="Lebar", jenis="angka", bawaan=160, minimum=4, maksimum=2000, satuan="pt"),
            Parameter(nama="tinggi", label="Tinggi", jenis="angka", bawaan=80, minimum=0, maksimum=2000, satuan="pt"),
            Parameter(nama="tebal_garis", label="Tebal garis", jenis="angka", bawaan=2, minimum=0, maksimum=20, satuan="pt"),
            P_WARNA,
            P_OPASITAS,
        ),
    )
)

_ANOTASI = [
    ("sorot-teks", "Sorot Teks", "Tandai bagian penting dengan sorotan berwarna.", "highlighter"),
    ("garis-bawah", "Garis Bawah", "Beri garis bawah pada area teks tertentu.", "underline"),
    ("coret-teks", "Coret Teks", "Tandai teks yang dicoret pada dokumen.", "strikethrough"),
    ("gambar-bebas", "Gambar Bebas", "Goreskan catatan tangan langsung pada halaman.", "pencil"),
    ("catatan-lengket", "Catatan Lengket", "Tambahkan catatan kecil yang menempel pada halaman.", "sticky-note"),
    ("komentar", "Komentar", "Sisipkan komentar pada area tertentu dokumen.", "message-square"),
]

for _kode, _nama, _ringkasan, _ikon in _ANOTASI:
    daftarkan_alat(
        Alat(
            kode=_kode,
            nama=_nama,
            ringkasan=_ringkasan,
            kategori="sunting",
            ikon=_ikon,
            masukan=("pdf",),
            kata_kunci="annotation anotasi tandai",
            parameter=(
                Parameter(
                    nama="teks",
                    label="Keterangan",
                    jenis="teks_panjang",
                    bawaan="",
                    bantuan="Dipakai sebagai isi komentar atau catatan.",
                ),
                P_HALAMAN,
                P_POSISI,
                Parameter(nama="lebar", label="Lebar area", jenis="angka", bawaan=200, minimum=10, maksimum=2000, satuan="pt"),
                Parameter(nama="tinggi", label="Tinggi area", jenis="angka", bawaan=40, minimum=4, maksimum=2000, satuan="pt"),
                P_WARNA,
                P_OPASITAS,
            ),
        )
    )

daftarkan_alat(
    Alat(
        kode="nomor-halaman",
        nama="Nomor Halaman",
        ringkasan="Tambahkan nomor halaman dengan format dan posisi pilihan.",
        kategori="sunting",
        ikon="hash",
        masukan=("pdf",),
        unggulan=True,
        kata_kunci="page number nomor halaman",
        parameter=(
            Parameter(
                nama="format",
                label="Format nomor",
                jenis="pilihan",
                bawaan="angka",
                pilihan=(
                    ("angka", "1, 2, 3"),
                    ("angka_total", "1 / 10"),
                    ("halaman_angka", "Halaman 1"),
                    ("romawi", "i, ii, iii"),
                ),
            ),
            Parameter(nama="mulai_dari", label="Mulai dari nomor", jenis="angka", bawaan=1, minimum=1),
            P_POSISI,
            P_UKURAN_FONT,
            P_WARNA,
            Parameter(nama="margin", label="Jarak dari tepi", jenis="angka", bawaan=28, minimum=0, maksimum=120, satuan="pt"),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="header-footer",
        nama="Header dan Footer",
        ringkasan="Tambahkan teks kepala dan kaki halaman secara konsisten.",
        kategori="sunting",
        ikon="panel-top",
        masukan=("pdf",),
        kata_kunci="header footer kepala kaki",
        parameter=(
            Parameter(nama="teks_header", label="Teks header", jenis="teks", bawaan="", bantuan="Mendukung {judul}, {tanggal}, dan {halaman}."),
            Parameter(nama="teks_footer", label="Teks footer", jenis="teks", bawaan="", bantuan="Mendukung {judul}, {tanggal}, dan {halaman}."),
            Parameter(nama="posisi_header", label="Perataan header", jenis="pilihan", bawaan="tengah", pilihan=(("kiri", "Kiri"), ("tengah", "Tengah"), ("kanan", "Kanan"))),
            Parameter(nama="posisi_footer", label="Perataan footer", jenis="pilihan", bawaan="tengah", pilihan=(("kiri", "Kiri"), ("tengah", "Tengah"), ("kanan", "Kanan"))),
            P_UKURAN_FONT,
            P_WARNA,
            Parameter(nama="garis_pemisah", label="Tambahkan garis pemisah", jenis="boolean", bawaan=True),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="watermark",
        nama="Watermark",
        ringkasan="Beri tanda air teks atau gambar pada seluruh halaman.",
        kategori="sunting",
        ikon="stamp",
        masukan=("pdf",),
        unggulan=True,
        kata_kunci="watermark tanda air cap",
        parameter=(
            Parameter(nama="teks", label="Teks watermark", jenis="teks", bawaan="RAHASIA"),
            P_POSISI,
            Parameter(nama="ukuran_font", label="Ukuran huruf", jenis="angka", bawaan=54, minimum=8, maksimum=200, satuan="pt"),
            P_WARNA,
            P_OPASITAS,
            Parameter(nama="miring", label="Miringkan watermark", jenis="boolean", bawaan=True),
            Parameter(nama="berulang", label="Ulangi di seluruh halaman", jenis="boolean", bawaan=False),
            P_HALAMAN,
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="sunting-metadata",
        nama="Sunting Metadata",
        ringkasan="Ubah judul, penulis, subjek, dan kata kunci dokumen.",
        kategori="sunting",
        ikon="file-pen",
        masukan=("pdf",),
        kata_kunci="metadata info properti",
        parameter=(
            Parameter(nama="judul", label="Judul", jenis="teks", bawaan=""),
            Parameter(nama="penulis", label="Penulis", jenis="teks", bawaan=""),
            Parameter(nama="subjek", label="Subjek", jenis="teks", bawaan=""),
            Parameter(nama="kata_kunci", label="Kata kunci", jenis="teks", bawaan="", bantuan="Pisahkan dengan tanda koma."),
            Parameter(nama="pembuat", label="Aplikasi pembuat", jenis="teks", bawaan="Dokuvia"),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="isi-formulir",
        nama="Isi Formulir PDF",
        ringkasan="Isi kolom formulir interaktif yang sudah ada di dalam PDF.",
        kategori="sunting",
        ikon="form-input",
        masukan=("pdf",),
        kata_kunci="form formulir isi",
        parameter=(
            Parameter(
                nama="nilai",
                label="Nilai kolom",
                jenis="teks_panjang",
                bawaan="",
                bantuan="Satu baris per kolom dengan format nama_kolom=nilai.",
                wajib=True,
            ),
            Parameter(nama="ratakan", label="Ratakan formulir setelah diisi", jenis="boolean", bawaan=False),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="buat-formulir",
        nama="Buat Kolom Formulir",
        ringkasan="Tambahkan kolom teks atau kotak centang pada dokumen.",
        kategori="sunting",
        ikon="square-pen",
        masukan=("pdf",),
        kata_kunci="form create buat formulir",
        parameter=(
            Parameter(nama="nama_kolom", label="Nama kolom", jenis="teks", bawaan="kolom_1", wajib=True),
            Parameter(
                nama="jenis_kolom",
                label="Jenis kolom",
                jenis="pilihan",
                bawaan="teks",
                pilihan=(("teks", "Teks"), ("centang", "Kotak centang")),
            ),
            P_HALAMAN,
            Parameter(nama="x", label="Posisi X", jenis="angka", bawaan=72, minimum=0, satuan="pt"),
            Parameter(nama="y", label="Posisi Y", jenis="angka", bawaan=72, minimum=0, satuan="pt"),
            Parameter(nama="lebar", label="Lebar kolom", jenis="angka", bawaan=200, minimum=20, satuan="pt"),
            Parameter(nama="tinggi", label="Tinggi kolom", jenis="angka", bawaan=24, minimum=10, satuan="pt"),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="tambah-tautan",
        nama="Tambah Tautan",
        ringkasan="Buat area yang dapat diklik menuju alamat tertentu.",
        kategori="sunting",
        ikon="link",
        masukan=("pdf",),
        kata_kunci="link tautan url",
        parameter=(
            Parameter(nama="url", label="Alamat tujuan", jenis="teks", bawaan="https://", wajib=True),
            P_HALAMAN,
            Parameter(nama="x", label="Posisi X", jenis="angka", bawaan=72, minimum=0, satuan="pt"),
            Parameter(nama="y", label="Posisi Y", jenis="angka", bawaan=72, minimum=0, satuan="pt"),
            Parameter(nama="lebar", label="Lebar area", jenis="angka", bawaan=200, minimum=10, satuan="pt"),
            Parameter(nama="tinggi", label="Tinggi area", jenis="angka", bawaan=24, minimum=6, satuan="pt"),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="hapus-anotasi",
        nama="Hapus Anotasi",
        ringkasan="Bersihkan komentar, sorotan, dan catatan dari dokumen.",
        kategori="sunting",
        ikon="eraser",
        masukan=("pdf",),
        kata_kunci="remove annotation hapus anotasi",
        parameter=(
            Parameter(
                nama="jenis",
                label="Jenis anotasi",
                jenis="pilihan",
                bawaan="semua",
                pilihan=(
                    ("semua", "Semua anotasi"),
                    ("teks", "Hanya anotasi teks"),
                    ("tautan", "Hanya tautan"),
                    ("formulir", "Hanya kolom formulir"),
                ),
            ),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="ratakan-anotasi",
        nama="Ratakan Anotasi",
        ringkasan="Jadikan anotasi bagian permanen dari halaman.",
        kategori="sunting",
        ikon="layers-2",
        masukan=("pdf",),
        kata_kunci="flatten ratakan anotasi",
    )
)

# ---------------------------------------------------------------------------
# D. Optimasi
# ---------------------------------------------------------------------------

daftarkan_alat(
    Alat(
        kode="kompres-pdf",
        nama="Kompres PDF",
        ringkasan="Perkecil ukuran berkas dengan tingkat kompresi pilihan.",
        kategori="optimasi",
        ikon="minimize-2",
        masukan=("pdf",),
        unggulan=True,
        kata_kunci="compress kompres perkecil",
        parameter=(
            Parameter(
                nama="tingkat",
                label="Tingkat kompresi",
                jenis="pilihan",
                bawaan="seimbang",
                pilihan=(
                    ("ringan", "Ringan - kualitas hampir tidak berubah"),
                    ("seimbang", "Seimbang - pengurangan ukuran wajar"),
                    ("kuat", "Kuat - ukuran sekecil mungkin"),
                ),
            ),
            Parameter(
                nama="hapus_metadata",
                label="Hapus metadata",
                jenis="boolean",
                bawaan=False,
            ),
            Parameter(
                nama="hapus_anotasi",
                label="Hapus anotasi dan komentar",
                jenis="boolean",
                bawaan=False,
            ),
        ),
        catatan="Ukuran hasil bergantung pada isi dokumen. Angka sebelum dan sesudah diambil langsung dari berkas nyata.",
    )
)

daftarkan_alat(
    Alat(
        kode="optimasi-gambar",
        nama="Optimasi Gambar",
        ringkasan="Kompres ulang gambar di dalam PDF tanpa mengubah tata letak.",
        kategori="optimasi",
        ikon="image-down",
        masukan=("pdf",),
        kata_kunci="optimize image gambar optimasi",
        parameter=(
            Parameter(nama="kualitas", label="Kualitas gambar", jenis="angka", bawaan=75, minimum=20, maksimum=95, satuan="%"),
            Parameter(nama="dpi_maks", label="Resolusi maksimum", jenis="angka", bawaan=150, minimum=72, maksimum=300, satuan="DPI"),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="kurangi-resolusi",
        nama="Kurangi Resolusi",
        ringkasan="Turunkan resolusi seluruh halaman dengan render ulang.",
        kategori="optimasi",
        ikon="scan",
        masukan=("pdf",),
        kata_kunci="resolution resolusi dpi",
        parameter=(
            Parameter(nama="dpi", label="Resolusi target", jenis="angka", bawaan=110, minimum=60, maksimum=300, satuan="DPI"),
            Parameter(nama="kualitas", label="Kualitas JPEG", jenis="angka", bawaan=72, minimum=30, maksimum=95, satuan="%"),
        ),
        catatan="Metode ini merender ulang halaman sehingga teks tidak lagi dapat dipilih.",
    )
)

daftarkan_alat(
    Alat(
        kode="hapus-metadata",
        nama="Hapus Metadata",
        ringkasan="Bersihkan informasi penulis, perangkat, dan jejak lainnya.",
        kategori="optimasi",
        ikon="shield-off",
        masukan=("pdf",),
        unggulan=True,
        kata_kunci="metadata privasi hapus",
        parameter=(
            Parameter(nama="pertahankan_judul", label="Pertahankan judul dokumen", jenis="boolean", bawaan=True),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="ratakan-pdf",
        nama="Ratakan PDF",
        ringkasan="Gabungkan lapisan formulir dan anotasi menjadi satu lapisan.",
        kategori="optimasi",
        ikon="combine",
        masukan=("pdf",),
        kata_kunci="flatten ratakan",
        parameter=(
            Parameter(nama="gabung_gambar", label="Ratakan halaman menjadi gambar", jenis="boolean", bawaan=False, bantuan="Menghasilkan dokumen yang tidak dapat disunting teksnya."),
            Parameter(nama="dpi", label="Resolusi render", jenis="angka", bawaan=150, minimum=72, maksimum=300, satuan="DPI"),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="perbaiki-pdf",
        nama="Perbaiki PDF",
        ringkasan="Coba pulihkan struktur dokumen yang rusak atau tidak lengkap.",
        kategori="optimasi",
        ikon="wrench",
        masukan=("pdf",),
        kata_kunci="repair perbaiki rusak",
        parameter=(
            Parameter(nama="buang_halaman_rusak", label="Lewati halaman yang gagal dibaca", jenis="boolean", bawaan=True),
        ),
        catatan="Perbaikan berhasil bila objek inti dokumen masih dapat dibaca. Kerusakan berat tidak dapat dipulihkan.",
    )
)

# ---------------------------------------------------------------------------
# E. Keamanan
# ---------------------------------------------------------------------------

daftarkan_alat(
    Alat(
        kode="kunci-pdf",
        nama="Kunci PDF",
        ringkasan="Lindungi dokumen dengan sandi agar hanya dapat dibuka pemiliknya.",
        kategori="keamanan",
        ikon="lock",
        masukan=("pdf",),
        unggulan=True,
        kata_kunci="protect lock kunci sandi password",
        parameter=(
            Parameter(nama="sandi", label="Sandi dokumen", jenis="teks", bawaan="", wajib=True, bantuan="Minimal 6 karakter. Sandi tidak pernah disimpan pada log."),
            Parameter(nama="sandi_pemilik", label="Sandi pemilik", jenis="teks", bawaan="", bantuan="Dipakai untuk mengubah izin dokumen. Boleh dikosongkan."),
            Parameter(
                nama="izin_cetak",
                label="Izinkan pencetakan",
                jenis="boolean",
                bawaan=True,
            ),
            Parameter(
                nama="izin_salin",
                label="Izinkan penyalinan teks",
                jenis="boolean",
                bawaan=False,
            ),
            Parameter(
                nama="izin_ubah",
                label="Izinkan penyuntingan",
                jenis="boolean",
                bawaan=False,
            ),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="buka-kunci-pdf",
        nama="Buka Kunci PDF",
        ringkasan="Hapus sandi dari dokumen yang Anda miliki atau berhak kelola.",
        kategori="keamanan",
        ikon="lock-open",
        masukan=("pdf",),
        kata_kunci="unlock buka kunci sandi",
        parameter=(
            Parameter(nama="sandi", label="Sandi saat ini", jenis="teks", bawaan="", wajib=True),
        ),
        catatan="Gunakan hanya pada dokumen milik Anda. Dokuvia tidak menyimpan sandi yang dimasukkan.",
    )
)

daftarkan_alat(
    Alat(
        kode="enkripsi-pdf",
        nama="Enkripsi Lanjutan",
        ringkasan="Terapkan enkripsi AES-256 dengan izin akses terperinci.",
        kategori="keamanan",
        ikon="key-round",
        masukan=("pdf",),
        kata_kunci="encrypt enkripsi aes",
        parameter=(
            Parameter(nama="sandi", label="Sandi dokumen", jenis="teks", bawaan="", wajib=True),
            Parameter(
                nama="algoritme",
                label="Algoritme",
                jenis="pilihan",
                bawaan="aes256",
                pilihan=(("aes256", "AES-256"), ("aes128", "AES-128")),
            ),
            Parameter(nama="izin_cetak", label="Izinkan pencetakan", jenis="boolean", bawaan=True),
            Parameter(nama="izin_salin", label="Izinkan penyalinan", jenis="boolean", bawaan=False),
            Parameter(nama="izin_ubah", label="Izinkan penyuntingan", jenis="boolean", bawaan=False),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="redaksi-pdf",
        nama="Redaksi Permanen",
        ringkasan="Hapus isi area tertentu secara permanen, bukan sekadar menutupinya.",
        kategori="keamanan",
        ikon="square-slash",
        masukan=("pdf",),
        unggulan=True,
        kata_kunci="redact redaksi sensor hapus permanen",
        parameter=(
            Parameter(nama="teks_target", label="Kata atau frasa yang dihapus", jenis="teks_panjang", bawaan="", bantuan="Satu frasa per baris. Seluruh kemunculan akan dihapus permanen."),
            P_HALAMAN,
            Parameter(nama="x", label="Area X", jenis="angka", bawaan=0, minimum=0, satuan="pt"),
            Parameter(nama="y", label="Area Y", jenis="angka", bawaan=0, minimum=0, satuan="pt"),
            Parameter(nama="lebar", label="Lebar area", jenis="angka", bawaan=0, minimum=0, satuan="pt"),
            Parameter(nama="tinggi", label="Tinggi area", jenis="angka", bawaan=0, minimum=0, satuan="pt"),
            Parameter(nama="warna", label="Warna penutup", jenis="warna", bawaan="#000000"),
        ),
        catatan=(
            "Redaksi menghapus teks dari lapisan dokumen lalu menutup area dengan kotak solid. "
            "Halaman yang diredaksi diubah menjadi gambar, sehingga seluruh teks pada halaman itu "
            "tidak lagi dapat dicari atau disalin. Tindakan ini tidak dapat dibatalkan."
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="tanda-tangan-pdf",
        nama="Tanda Tangan Digital",
        ringkasan="Terapkan tanda tangan digital dengan sertifikat yang Anda miliki.",
        kategori="keamanan",
        ikon="pen-tool",
        masukan=("pdf", "sertifikat"),
        minimal_berkas=1,
        maksimal_berkas=2,
        unggulan=True,
        kata_kunci="signature tanda tangan sign",
        parameter=(
            Parameter(
                nama="jenis",
                label="Jenis tanda tangan",
                jenis="pilihan",
                bawaan="visual",
                pilihan=(
                    ("visual", "Tanda tangan visual pada halaman"),
                    ("sertifikat", "Sertifikat digital PKCS#12"),
                ),
            ),
            Parameter(nama="nama_penanda_tangan", label="Nama penanda tangan", jenis="teks", bawaan="", bantuan="Untuk tanda tangan visual."),
            Parameter(nama="alasan", label="Alasan penandatanganan", jenis="teks", bawaan=""),
            Parameter(nama="sandi_sertifikat", label="Sandi sertifikat", jenis="teks", bawaan="", bantuan="Hanya dipakai untuk mode sertifikat dan tidak disimpan."),
            P_HALAMAN,
            P_POSISI,
            Parameter(nama="lebar", label="Lebar kotak tanda tangan", jenis="angka", bawaan=180, minimum=40, satuan="pt"),
        ),
        catatan="Tanda tangan visual bukan tanda tangan digital tersertifikasi. Verifikasi kriptografis hanya berlaku untuk tanda tangan bersertifikat.",
    )
)

daftarkan_alat(
    Alat(
        kode="verifikasi-tanda-tangan",
        nama="Verifikasi Tanda Tangan",
        ringkasan="Periksa keberadaan dan keabsahan tanda tangan digital.",
        kategori="keamanan",
        ikon="badge-check",
        masukan=("pdf",),
        kata_kunci="verify verifikasi signature",
        parameter=(),
        hasil_banyak=False,
    )
)

daftarkan_alat(
    Alat(
        kode="bandingkan-pdf",
        nama="Bandingkan Dokumen",
        ringkasan="Temukan perbedaan teks antara dua versi dokumen.",
        kategori="keamanan",
        ikon="git-compare",
        masukan=("pdf",),
        minimal_berkas=2,
        maksimal_berkas=2,
        unggulan=True,
        kata_kunci="compare bandingkan diff beda",
        parameter=(
            Parameter(
                nama="format_laporan",
                label="Format laporan",
                jenis="pilihan",
                bawaan="html",
                pilihan=(("html", "Laporan HTML"), ("teks", "Laporan teks"), ("pdf", "Laporan PDF")),
            ),
            Parameter(nama="abaikan_spasi", label="Abaikan perbedaan spasi", jenis="boolean", bawaan=True),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="atur-izin-pdf",
        nama="Atur Izin Dokumen",
        ringkasan="Ubah izin cetak, salin, dan sunting tanpa mengubah sandi buka.",
        kategori="keamanan",
        ikon="sliders-horizontal",
        masukan=("pdf",),
        kata_kunci="permission izin akses",
        parameter=(
            Parameter(nama="sandi_pemilik", label="Sandi pemilik", jenis="teks", bawaan="", wajib=True),
            Parameter(nama="izin_cetak", label="Izinkan pencetakan", jenis="boolean", bawaan=True),
            Parameter(nama="izin_salin", label="Izinkan penyalinan", jenis="boolean", bawaan=True),
            Parameter(nama="izin_ubah", label="Izinkan penyuntingan", jenis="boolean", bawaan=False),
            Parameter(nama="izin_anotasi", label="Izinkan anotasi", jenis="boolean", bawaan=True),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="verifikasi-integritas",
        nama="Verifikasi Integritas",
        ringkasan="Hitung sidik digital dan periksa keutuhan berkas.",
        kategori="keamanan",
        ikon="fingerprint",
        masukan=("pdf",),
        kata_kunci="integrity integritas hash sha",
        parameter=(),
    )
)

# ---------------------------------------------------------------------------
# F. OCR dan kecerdasan dokumen
# ---------------------------------------------------------------------------

daftarkan_alat(
    Alat(
        kode="ocr-pdf",
        nama="OCR PDF",
        ringkasan="Kenali teks pada dokumen pindaian dan hasilkan berkas teks.",
        kategori="ocr",
        ikon="scan-text",
        masukan=("pdf",),
        unggulan=True,
        mesin=("tesseract",),
        kata_kunci="ocr pindai scan teks",
        parameter=(
            Parameter(
                nama="bahasa",
                label="Bahasa dokumen",
                jenis="pilihan",
                bawaan="ind+eng",
                pilihan=(
                    ("ind", "Bahasa Indonesia"),
                    ("eng", "English"),
                    ("ind+eng", "Indonesia dan English"),
                ),
            ),
            P_HALAMAN,
            Parameter(
                nama="format_keluaran",
                label="Format hasil",
                jenis="pilihan",
                bawaan="teks",
                pilihan=(("teks", "Berkas teks"), ("json", "JSON terstruktur"), ("markdown", "Markdown")),
            ),
        ),
        catatan="OCR membutuhkan mesin Tesseract beserta data bahasa yang terpasang pada server.",
    )
)

daftarkan_alat(
    Alat(
        kode="pdf-tercari",
        nama="PDF Dapat Dicari",
        ringkasan="Tambahkan lapisan teks tak terlihat agar dokumen dapat dicari.",
        kategori="ocr",
        ikon="search",
        masukan=("pdf",),
        mesin=("tesseract",),
        unggulan=True,
        kata_kunci="searchable ocr cari",
        parameter=(
            Parameter(
                nama="bahasa",
                label="Bahasa dokumen",
                jenis="pilihan",
                bawaan="ind+eng",
                pilihan=(("ind", "Bahasa Indonesia"), ("eng", "English"), ("ind+eng", "Indonesia dan English")),
            ),
            P_HALAMAN,
        ),
        catatan="Lapisan teks ditempatkan di atas gambar halaman sehingga hasil pencarian tetap akurat.",
    )
)

daftarkan_alat(
    Alat(
        kode="ekstrak-teks",
        nama="Ekstrak Teks",
        ringkasan="Ambil seluruh teks dari lapisan dokumen tanpa OCR.",
        kategori="ocr",
        ikon="text-cursor-input",
        masukan=("pdf",),
        unggulan=True,
        kata_kunci="extract text ekstrak teks",
        parameter=(
            P_HALAMAN,
            Parameter(
                nama="format_keluaran",
                label="Format hasil",
                jenis="pilihan",
                bawaan="teks",
                pilihan=(("teks", "Berkas teks"), ("markdown", "Markdown"), ("json", "JSON")),
            ),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="ekstrak-gambar",
        nama="Ekstrak Gambar",
        ringkasan="Ambil seluruh gambar yang tertanam di dalam dokumen.",
        kategori="ocr",
        ikon="images",
        masukan=("pdf",),
        unggulan=True,
        kata_kunci="extract image ekstrak gambar",
        parameter=(
            Parameter(
                nama="format",
                label="Format gambar",
                jenis="pilihan",
                bawaan="png",
                pilihan=(("png", "PNG"), ("jpg", "JPG")),
            ),
            Parameter(nama="ukuran_minimal", label="Ukuran minimal", jenis="angka", bawaan=64, minimum=0, maksimum=2000, satuan="px"),
            Parameter(nama="bungkus_zip", label="Bungkus hasil dalam ZIP", jenis="boolean", bawaan=True),
        ),
        hasil_banyak=True,
    )
)

daftarkan_alat(
    Alat(
        kode="ekstrak-tabel",
        nama="Ekstrak Tabel",
        ringkasan="Kenali tabel pada dokumen dan ekspor ke CSV atau Excel.",
        kategori="ocr",
        ikon="table-2",
        masukan=("pdf",),
        kata_kunci="table tabel csv excel",
        parameter=(
            Parameter(
                nama="format",
                label="Format hasil",
                jenis="pilihan",
                bawaan="xlsx",
                pilihan=(("xlsx", "Excel"), ("csv", "CSV")),
            ),
            P_HALAMAN,
        ),
        catatan="Deteksi tabel bekerja paling baik pada tabel bergaris dengan struktur rapi.",
    )
)

daftarkan_alat(
    Alat(
        kode="ekstrak-metadata",
        nama="Ekstrak Metadata",
        ringkasan="Ekspor seluruh metadata dokumen ke berkas JSON.",
        kategori="ocr",
        ikon="tags",
        masukan=("pdf",),
        kata_kunci="metadata info ekspor",
        parameter=(),
    )
)

daftarkan_alat(
    Alat(
        kode="teks-per-halaman",
        nama="Teks per Halaman",
        ringkasan="Pisahkan hasil ekstraksi teks untuk setiap halaman.",
        kategori="ocr",
        ikon="rows-3",
        masukan=("pdf",),
        kata_kunci="per page halaman teks",
        parameter=(
            Parameter(nama="pisah_berkas", label="Simpan setiap halaman sebagai berkas terpisah", jenis="boolean", bawaan=False),
        ),
        hasil_banyak=True,
    )
)

daftarkan_alat(
    Alat(
        kode="pdf-ke-json-ocr",
        nama="PDF ke JSON (OCR)",
        ringkasan="Hasilkan JSON terstruktur dari dokumen pindaian melalui OCR.",
        kategori="ocr",
        ikon="braces",
        masukan=("pdf",),
        mesin=("tesseract",),
        kata_kunci="json ocr struktur",
        parameter=(
            Parameter(nama="bahasa", label="Bahasa dokumen", jenis="pilihan", bawaan="ind+eng", pilihan=(("ind", "Bahasa Indonesia"), ("eng", "English"), ("ind+eng", "Indonesia dan English"))),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="pdf-ke-markdown-ocr",
        nama="PDF ke Markdown (OCR)",
        ringkasan="Ubah dokumen pindaian menjadi Markdown yang tertata.",
        kategori="ocr",
        ikon="file-code-2",
        masukan=("pdf",),
        mesin=("tesseract",),
        kata_kunci="markdown ocr",
        parameter=(
            Parameter(nama="bahasa", label="Bahasa dokumen", jenis="pilihan", bawaan="ind+eng", pilihan=(("ind", "Bahasa Indonesia"), ("eng", "English"), ("ind+eng", "Indonesia dan English"))),
        ),
    )
)

# ---------------------------------------------------------------------------
# G. Alat lanjutan
# ---------------------------------------------------------------------------

daftarkan_alat(
    Alat(
        kode="ekstrak-lampiran",
        nama="Ekstrak Lampiran",
        ringkasan="Ambil berkas yang tertanam sebagai lampiran di dalam PDF.",
        kategori="lanjutan",
        ikon="paperclip",
        masukan=("pdf",),
        kata_kunci="attachment lampiran",
        parameter=(),
        hasil_banyak=True,
    )
)

daftarkan_alat(
    Alat(
        kode="inspektur-metadata",
        nama="Inspektur Metadata",
        ringkasan="Tampilkan seluruh metadata dan struktur internal dokumen.",
        kategori="lanjutan",
        ikon="search-code",
        masukan=("pdf",),
        kata_kunci="inspect inspektur metadata",
        parameter=(),
    )
)

daftarkan_alat(
    Alat(
        kode="pratinjau-halaman",
        nama="Pratinjau Halaman",
        ringkasan="Hasilkan gambar pratinjau seluruh halaman dalam satu ZIP.",
        kategori="lanjutan",
        ikon="gallery-thumbnails",
        masukan=("pdf",),
        kata_kunci="preview pratinjau thumbnail",
        parameter=(
            Parameter(nama="dpi", label="Resolusi", jenis="angka", bawaan=96, minimum=48, maksimum=200, satuan="DPI"),
        ),
        hasil_banyak=True,
    )
)

daftarkan_alat(
    Alat(
        kode="validasi-pdfa",
        nama="Validasi PDF/A",
        ringkasan="Periksa kesesuaian dokumen dengan standar pengarsipan PDF/A.",
        kategori="lanjutan",
        ikon="clipboard-check",
        masukan=("pdf",),
        kata_kunci="pdfa validasi arsip",
        parameter=(),
        catatan="Pemeriksaan mencakup keberadaan metadata XMP, font tertanam, dan enkripsi. Validasi penuh membutuhkan veraPDF.",
    )
)

daftarkan_alat(
    Alat(
        kode="informasi-dokumen",
        nama="Informasi Dokumen",
        ringkasan="Ringkas jumlah halaman, ukuran, dan properti teknis dokumen.",
        kategori="lanjutan",
        ikon="info",
        masukan=("pdf",),
        kata_kunci="info informasi ringkasan",
        parameter=(),
    )
)

daftarkan_alat(
    Alat(
        kode="pindai-ke-pdf",
        nama="Pindai ke PDF",
        ringkasan="Susun hasil pindaian kamera atau pemindai menjadi PDF.",
        kategori="lanjutan",
        ikon="scan-line",
        masukan=("gambar",),
        maksimal_berkas=50,
        kata_kunci="scan pindai kamera",
        parameter=(
            Parameter(
                nama="ukuran",
                label="Ukuran halaman",
                jenis="pilihan",
                bawaan="a4",
                pilihan=(("a4", "A4"), ("letter", "Letter"), ("sesuai_gambar", "Mengikuti gambar")),
            ),
            Parameter(nama="tingkatkan", label="Tingkatkan kontras hasil pindaian", jenis="boolean", bawaan=True),
            Parameter(nama="hitam_putih", label="Ubah ke hitam putih", jenis="boolean", bawaan=False),
        ),
    )
)

daftarkan_alat(
    Alat(
        kode="susun-gambar",
        nama="Susun Gambar ke PDF",
        ringkasan="Atur banyak gambar menjadi dokumen PDF dengan tata letak rapi.",
        kategori="lanjutan",
        ikon="layout-dashboard",
        masukan=("gambar",),
        maksimal_berkas=50,
        kata_kunci="grid susun gambar album",
        parameter=(
            Parameter(nama="kolom", label="Jumlah kolom", jenis="angka", bawaan=2, minimum=1, maksimum=6),
            Parameter(nama="jarak", label="Jarak antar gambar", jenis="angka", bawaan=12, minimum=0, maksimum=60, satuan="pt"),
            Parameter(nama="ukuran", label="Ukuran halaman", jenis="pilihan", bawaan="a4", pilihan=(("a4", "A4"), ("letter", "Letter"), ("a3", "A3"))),
        ),
    )
)
