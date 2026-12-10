# Daftar Fitur

Dokumen ini mendaftar seluruh kemampuan Dokuvia versi 1.0.0 secara lengkap: 82 alat pemrosesan dokumen, fitur akun, fitur antarmuka, dan fitur operasional.

Untuk status kelengkapan setiap kemampuan secara jujur, lihat [Matriks Kelengkapan Fitur](MATRIKS_KELENGKAPAN_FITUR.md). Untuk panduan pemakaian, lihat [Panduan Pengguna](PANDUAN_PENGGUNA.md).

---

## 1. Ringkasan

| Kategori | Jumlah alat |
| --- | --- |
| Atur Halaman | 14 |
| Konversi | 19 |
| Sunting dan Anotasi | 18 |
| Kompresi dan Optimasi | 6 |
| Keamanan Dokumen | 9 |
| OCR dan Kecerdasan Dokumen | 9 |
| Alat Lanjutan | 7 |
| **Total** | **82** |

Jenis berkas masukan yang didukung:

| Jenis | Ekstensi | Batas ukuran |
| --- | --- | --- |
| PDF | `.pdf` | 50 MB |
| Gambar | `.jpg`, `.jpeg`, `.png`, `.webp`, `.tif`, `.tiff`, `.bmp`, `.gif` | 25 MB |
| Word | `.docx`, `.doc`, `.rtf`, `.odt` | 50 MB |
| Excel | `.xlsx`, `.xls`, `.csv`, `.ods` | 50 MB |
| Presentasi | `.pptx`, `.ppt`, `.odp` | 50 MB |
| Teks | `.txt`, `.md`, `.markdown`, `.csv`, `.json` | 10 MB |
| HTML | `.html`, `.htm` | 10 MB |
| OpenDocument | `.odt`, `.ods`, `.odp`, `.odg` | 50 MB |
| Sertifikat | `.p12`, `.pfx` | 5 MB |

---

## 2. Atur Halaman (14 alat)

Kategori ini bekerja pada struktur halaman tanpa mengubah isi.

### 2.1 Gabungkan PDF

Menyatukan beberapa dokumen PDF menjadi satu berkas.

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `tambah_pemisah` | boolean | mati | Menyisipkan halaman kosong di antara dokumen |
| `daftar_isi` | boolean | mati | Menambahkan halaman daftar isi di awal |

Menerima hingga 30 berkas. Urutan hasil mengikuti urutan unggahan.

### 2.2 Pisahkan PDF

Memecah satu dokumen menjadi beberapa berkas.

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `mode` | pilihan | per halaman | Mode pemisahan |
| `jumlah_per_berkas` | angka | 1 | Dipakai pada mode jumlah tetap |
| `rentang` | teks | kosong | Dipakai pada mode rentang, misalnya `1-3,4-6` |
| `ukuran_maks` | angka | 0 | Dipakai pada mode ukuran, dalam MB |
| `gabung_zip` | boolean | hidup | Membuat arsip ZIP berisi seluruh hasil |

Menghasilkan satu berkas per bagian, ditambah satu arsip ZIP bila `gabung_zip` aktif.

### 2.3 Ekstrak Halaman

Mengambil halaman tertentu menjadi dokumen baru.

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `halaman` | teks | `1` | Daftar halaman, misalnya `1,3,5-8` |
| `pisah_tiap_halaman` | boolean | mati | Menghasilkan satu berkas per halaman |

### 2.4 Hapus Halaman

Membuang halaman yang tidak diperlukan.

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `halaman` | teks | kosong | Halaman yang dihapus, misalnya `2,4-6` |

### 2.5 Ambil Rentang Halaman

Menyalin satu rentang berurutan ke dokumen baru.

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `halaman_awal` | angka | 1 | Halaman pertama |
| `halaman_akhir` | angka | 1 | Halaman terakhir |

### 2.6 Atur Halaman

Menyusun ulang urutan halaman dengan pratinjau visual.

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `urutan` | teks | kosong | Urutan baru, misalnya `3,1,2` |
| `hapus_sisa` | boolean | hidup | Membuang halaman yang tidak disebut pada urutan |

### 2.7 Susun Ulang Halaman

Menentukan urutan manual termasuk pengulangan.

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `urutan` | teks | kosong | Dapat memuat halaman berulang, misalnya `1,1,2,3,3` |

Berbeda dari Atur Halaman, alat ini mengizinkan halaman yang sama muncul lebih dari sekali.

### 2.8 Balik Urutan Halaman

Membalik urutan seluruh halaman dari akhir ke awal. Tidak memiliki parameter.

### 2.9 Duplikat Halaman

Menggandakan halaman tertentu tepat setelah halaman aslinya.

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `halaman` | teks | `1` | Halaman yang digandakan |
| `jumlah_salinan` | angka | 1 | Jumlah salinan tambahan |

### 2.10 Putar Halaman

Memutar seluruh atau sebagian halaman.

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `sudut` | pilihan | 90 | 90, 180, atau 270 derajat |
| `halaman` | teks | kosong | Kosong berarti seluruh halaman |

### 2.11 Potong Halaman

Memangkas margin atau area tertentu pada setiap halaman.

| Parameter | Jenis | Bawaan | Satuan |
| --- | --- | --- | --- |
| `atas` | angka | 0 | poin |
| `bawah` | angka | 0 | poin |
| `kiri` | angka | 0 | poin |
| `kanan` | angka | 0 | poin |
| `halaman` | teks | kosong | Kosong berarti seluruh halaman |

### 2.12 Tambah Halaman Kosong

Menyisipkan halaman kosong pada posisi tertentu.

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `posisi_sisip` | angka | 1 | Posisi penyisipan |
| `jumlah` | angka | 1 | Jumlah halaman yang disisipkan |
| `ukuran` | pilihan | mengikuti dokumen | Ukuran halaman baru |

### 2.13 Ubah Orientasi

Mengubah orientasi halaman menjadi lanskap atau potret.

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `orientasi` | pilihan | potret | `potret` atau `lanskap` |

### 2.14 Ubah Ukuran Halaman

Menyamakan ukuran seluruh halaman ke standar tertentu.

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `ukuran` | pilihan | A4 | A4, A3, A5, Letter, Legal |
| `sesuaikan_isi` | boolean | hidup | Menskalakan isi agar pas pada ukuran baru |

---

## 3. Konversi (19 alat)

### 3.1 Konversi ke PDF

Sembilan alat. Tujuh di antaranya memerlukan LibreOffice.

| Alat | Kode | Masukan | Mesin |
| --- | --- | --- | --- |
| Word ke PDF | `word-ke-pdf` | DOCX, DOC, RTF, ODT | LibreOffice |
| Excel ke PDF | `excel-ke-pdf` | XLSX, XLS, CSV, ODS | LibreOffice |
| PowerPoint ke PDF | `powerpoint-ke-pdf` | PPTX, PPT, ODP | LibreOffice |
| OpenDocument ke PDF | `odf-ke-pdf` | ODT, ODS, ODP, ODG | LibreOffice |
| HTML ke PDF | `html-ke-pdf` | HTML, HTM | LibreOffice |
| Teks ke PDF | `txt-ke-pdf` | TXT, MD, CSV, JSON | Tidak ada |
| Gambar ke PDF | `gambar-ke-pdf` | Semua format gambar | Tidak ada |
| JPG ke PDF | `jpg-ke-pdf` | JPG, JPEG | Tidak ada |
| PNG ke PDF | `png-ke-pdf` | PNG | Tidak ada |

Parameter yang sama berlaku untuk seluruh alat pada kelompok ini:

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `ukuran` | pilihan | A4 | Ukuran halaman hasil |
| `orientasi` | pilihan | potret | Orientasi halaman hasil |
| `margin` | angka | 20 | Margin dalam milimeter |

Alat gambar memiliki parameter tambahan `tata_letak`: satu gambar per halaman, dua per halaman, atau mengikuti ukuran asli.

### 3.2 Konversi dari PDF

Sepuluh alat. Sebagian besar memerlukan pypdfium2 untuk rendering.

| Alat | Kode | Hasil | Mesin |
| --- | --- | --- | --- |
| PDF ke Word | `pdf-ke-word` | DOCX | Tidak ada |
| PDF ke Excel | `pdf-ke-excel` | XLSX | Tidak ada |
| PDF ke PowerPoint | `pdf-ke-powerpoint` | PPTX berisi gambar per slide | pdfium |
| PDF ke Teks | `pdf-ke-txt` | TXT | Tidak ada |
| PDF ke Markdown | `pdf-ke-markdown` | MD | Tidak ada |
| PDF ke HTML | `pdf-ke-html` | HTML | Tidak ada |
| PDF ke JSON | `pdf-ke-json` | JSON terstruktur | Tidak ada |
| PDF ke PNG | `pdf-ke-png` | Satu PNG per halaman | pdfium |
| PDF ke JPG | `pdf-ke-jpg` | Satu JPG per halaman | pdfium |
| PDF ke PDF/A | `pdf-ke-pdfa` | PDF/A | Tidak ada |

Parameter bersama:

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `halaman` | teks | kosong | Kosong berarti seluruh halaman |
| `kualitas` | pilihan | tinggi | Rendah, sedang, tinggi |
| `dpi` | angka | 150 | Resolusi untuk hasil gambar |

---

## 4. Sunting dan Anotasi (18 alat)

### 4.1 Alat penanda

Lima alat yang menghasilkan anotasi PDF sesungguhnya, bukan gambar.

| Alat | Kode | Subtipe anotasi |
| --- | --- | --- |
| Sorot Teks | `sorot-teks` | `/Highlight` |
| Garis Bawah | `garis-bawah` | `/Underline` |
| Coret Teks | `coret-teks` | `/StrikeOut` |
| Catatan Lengket | `catatan-lengket` | `/FreeText` |
| Komentar | `komentar` | `/Text` |

Parameter bersama:

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `teks` | teks | kosong | Isi anotasi atau teks yang ditandai |
| `halaman` | angka | 1 | Halaman tujuan |
| `posisi` | pilihan | khusus | Posisi prasetel atau khusus |
| `lebar` | angka | 200 | Lebar area, dalam poin |
| `tinggi` | angka | 24 | Tinggi area, dalam poin |
| `warna` | warna | `#ffeb3b` | Warna penanda |
| `opasitas` | angka | 1 | Nilai 0 sampai 1 |

Karena kelima alat ini menghasilkan anotasi sungguhan, hasilnya dapat dihapus dengan Hapus Anotasi dan dapat dijadikan permanen dengan Ratakan Anotasi.

### 4.2 Alat isi halaman

| Alat | Kode | Kegunaan |
| --- | --- | --- |
| Tambah Teks | `tambah-teks` | Menyisipkan teks baru pada posisi tertentu |
| Tambah Gambar | `tambah-gambar` | Menempelkan gambar pada halaman |
| Tambah Bentuk | `tambah-bentuk` | Menggambar persegi, elips, atau garis |
| Tambah Tautan | `tambah-tautan` | Membuat area yang dapat diklik |
| Gambar Bebas | `gambar-bebas` | Menggores catatan tangan |
| Watermark | `watermark` | Tanda air teks pada seluruh halaman |
| Nomor Halaman | `nomor-halaman` | Nomor halaman dengan format dan posisi |
| Header dan Footer | `header-footer` | Teks kepala dan kaki halaman |

Parameter Watermark:

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `teks` | teks | `RAHASIA` | Teks tanda air |
| `posisi` | pilihan | tengah | Sembilan posisi atau khusus |
| `ukuran_font` | angka | 48 | Ukuran huruf, dalam poin |
| `warna` | warna | `#999999` | Warna teks |
| `opasitas` | angka | 0.3 | Nilai 0 sampai 1 |
| `miring` | boolean | hidup | Memutar teks 45 derajat |
| `berulang` | boolean | mati | Mengulang tanda air di seluruh halaman |
| `halaman` | teks | kosong | Kosong berarti seluruh halaman |

Parameter Nomor Halaman:

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `format` | teks | `{n}` | Pola penomoran, mendukung `{n}` dan `{total}` |
| `mulai_dari` | angka | 1 | Nomor awal |
| `posisi` | pilihan | bawah tengah | Posisi pada halaman |
| `ukuran_font` | angka | 10 | Ukuran huruf |
| `warna` | warna | `#333333` | Warna teks |
| `margin` | angka | 24 | Jarak dari tepi, dalam poin |

### 4.3 Alat pengelola anotasi dan formulir

| Alat | Kode | Kegunaan |
| --- | --- | --- |
| Hapus Anotasi | `hapus-anotasi` | Membersihkan komentar, sorotan, dan catatan |
| Ratakan Anotasi | `ratakan-anotasi` | Menjadikan anotasi bagian permanen halaman |
| Sunting Metadata | `sunting-metadata` | Mengubah judul, penulis, subjek, kata kunci |
| Buat Kolom Formulir | `buat-formulir` | Menambahkan kolom teks atau kotak centang |
| Isi Formulir PDF | `isi-formulir` | Mengisi kolom formulir yang sudah ada |

Parameter Hapus Anotasi:

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `jenis` | pilihan | semua | Semua, sorotan, catatan, tautan, formulir |

Parameter Sunting Metadata: `judul`, `penulis`, `subjek`, `kata_kunci`, `pembuat`. Seluruhnya berupa teks dan boleh dikosongkan untuk menghapus nilai.

---

## 5. Kompresi dan Optimasi (6 alat)

| Alat | Kode | Kegunaan |
| --- | --- | --- |
| Kompres PDF | `kompres-pdf` | Memperkecil ukuran dengan tingkat kompresi pilihan |
| Optimasi Gambar | `optimasi-gambar` | Mengompres ulang gambar tertanam tanpa mengubah tata letak |
| Kurangi Resolusi | `kurangi-resolusi` | Menurunkan resolusi dengan render ulang seluruh halaman |
| Hapus Metadata | `hapus-metadata` | Membersihkan informasi penulis, perangkat, dan jejak |
| Perbaiki PDF | `perbaiki-pdf` | Mencoba memulihkan struktur dokumen yang rusak |
| Ratakan PDF | `ratakan-pdf` | Menggabungkan lapisan formulir dan anotasi |

Parameter Kompres PDF:

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `tingkat` | pilihan | sedang | Rendah, sedang, tinggi, maksimum |
| `hapus_metadata` | boolean | mati | Ikut membersihkan metadata |
| `hapus_anotasi` | boolean | mati | Ikut membersihkan anotasi |

Parameter Optimasi Gambar: `kualitas` (1 sampai 100, bawaan 75) dan `dpi_maks` (bawaan 150). Gambar yang lebih besar dari `dpi_maks` akan diturunkan resolusinya.

Parameter Ratakan PDF: `gabung_gambar` (boolean) dan `dpi` (bawaan 150). Alat ini merender setiap halaman menjadi gambar, sehingga teks hasilnya tidak lagi dapat dipilih atau dicari.

---

## 6. Keamanan Dokumen (9 alat)

| Alat | Kode | Kegunaan |
| --- | --- | --- |
| Kunci PDF | `kunci-pdf` | Melindungi dokumen dengan sandi |
| Buka Kunci PDF | `buka-kunci-pdf` | Menghapus sandi dari dokumen milik sendiri |
| Enkripsi Lanjutan | `enkripsi-pdf` | Enkripsi AES-256 dengan izin terperinci |
| Atur Izin Dokumen | `atur-izin-pdf` | Mengubah izin tanpa mengubah sandi buka |
| Redaksi Permanen | `redaksi-pdf` | Menghapus isi area tertentu secara permanen |
| Tanda Tangan Digital | `tanda-tangan-pdf` | Menerapkan tanda tangan PAdES |
| Verifikasi Tanda Tangan | `verifikasi-tanda-tangan` | Memeriksa keberadaan dan keabsahan tanda tangan |
| Verifikasi Integritas | `verifikasi-integritas` | Menghitung sidik digital dan memeriksa keutuhan |
| Bandingkan Dokumen | `bandingkan-pdf` | Menemukan perbedaan teks antara dua versi |

Parameter Kunci PDF:

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `sandi` | teks | wajib | Sandi untuk membuka dokumen |
| `sandi_pemilik` | teks | kosong | Sandi pemilik untuk mengubah izin |
| `izin_cetak` | boolean | hidup | Mengizinkan pencetakan |
| `izin_salin` | boolean | hidup | Mengizinkan penyalinan teks |
| `izin_ubah` | boolean | mati | Mengizinkan penyuntingan |

Parameter Enkripsi Lanjutan menambahkan `algoritme` dengan pilihan AES-256, AES-128, dan RC4-128.

Parameter Redaksi Permanen:

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `teks_target` | teks | kosong | Teks yang dicari dan diredaksi |
| `halaman` | teks | kosong | Halaman yang diredaksi |
| `x`, `y`, `lebar`, `tinggi` | angka | 0 | Area yang diredaksi, dalam poin |
| `warna` | warna | `#000000` | Warna penutup |

Catatan penting: alat ini merender halaman menjadi gambar, sehingga seluruh teks pada halaman yang diredaksi hilang, bukan hanya bagian yang ditandai.

Parameter Tanda Tangan Digital:

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `jenis` | pilihan | tidak terlihat | Tidak terlihat atau terlihat |
| `nama_penanda_tangan` | teks | kosong | Nama yang tampil pada tanda tangan |
| `alasan` | teks | kosong | Alasan penandatanganan |
| `sandi_sertifikat` | teks | wajib | Sandi berkas PKCS#12. Tidak disimpan |
| `halaman` | angka | 1 | Halaman tempat tanda tangan tampil |
| `posisi` | pilihan | bawah kanan | Posisi tanda tangan |
| `lebar` | angka | 180 | Lebar area tanda tangan |

Memerlukan berkas sertifikat `.p12` atau `.pfx` sebagai masukan tambahan.

---

## 7. OCR dan Kecerdasan Dokumen (9 alat)

| Alat | Kode | Kegunaan | Mesin |
| --- | --- | --- | --- |
| OCR PDF | `ocr-pdf` | Mengenali teks dan menghasilkan berkas teks | Tesseract |
| PDF Dapat Dicari | `pdf-tercari` | Menambahkan lapisan teks tak terlihat | Tesseract |
| PDF ke JSON (OCR) | `pdf-ke-json-ocr` | JSON terstruktur dari dokumen pindaian | Tesseract |
| PDF ke Markdown (OCR) | `pdf-ke-markdown-ocr` | Markdown dari dokumen pindaian | Tesseract |
| Ekstrak Teks | `ekstrak-teks` | Mengambil teks dari lapisan dokumen | Tidak ada |
| Ekstrak Tabel | `ekstrak-tabel` | Mengenali tabel dan mengekspor ke CSV atau Excel | Tidak ada |
| Ekstrak Gambar | `ekstrak-gambar` | Mengambil gambar yang tertanam | Tidak ada |
| Ekstrak Metadata | `ekstrak-metadata` | Mengekspor metadata ke JSON | Tidak ada |
| Teks per Halaman | `teks-per-halaman` | Memisahkan teks untuk setiap halaman | Tidak ada |

Parameter OCR:

| Parameter | Jenis | Bawaan | Keterangan |
| --- | --- | --- | --- |
| `bahasa` | pilihan | ind+eng | Bahasa pengenalan |
| `halaman` | teks | kosong | Kosong berarti seluruh halaman |
| `format_keluaran` | pilihan | teks | Teks, JSON, atau Markdown |

Parameter Ekstrak Tabel: `format` (CSV atau Excel) dan `halaman` (kosong berarti seluruh halaman). Alat ini bekerja dengan menganalisis posisi karakter pada halaman, sehingga tabel dengan garis pemisah jelas dikenali lebih baik.

Parameter Ekstrak Gambar: `format` (PNG, JPG, atau asli), `ukuran_minimal` (dalam piksel), dan `bungkus_zip` (boolean).

---

## 8. Alat Lanjutan (7 alat)

| Alat | Kode | Kegunaan |
| --- | --- | --- |
| Informasi Dokumen | `informasi-dokumen` | Meringkas halaman, ukuran, dan properti teknis |
| Inspektur Metadata | `inspektur-metadata` | Menampilkan metadata dan struktur internal |
| Ekstrak Lampiran | `ekstrak-lampiran` | Mengambil berkas yang tertanam sebagai lampiran |
| Pratinjau Halaman | `pratinjau-halaman` | Menghasilkan gambar pratinjau seluruh halaman |
| Validasi PDF/A | `validasi-pdfa` | Memeriksa kesesuaian dengan standar pengarsipan |
| Pindai ke PDF | `pindai-ke-pdf` | Menyusun hasil pindaian menjadi PDF |
| Susun Gambar ke PDF | `susun-gambar` | Mengatur banyak gambar dengan tata letak rapi |

Parameter Pindai ke PDF: `ukuran`, `tingkatkan` (boolean untuk penajaman), dan `hitam_putih` (boolean).

Parameter Susun Gambar ke PDF: `kolom` (jumlah kolom per halaman), `jarak` (dalam poin), dan `ukuran` (ukuran halaman).

Parameter Pratinjau Halaman: `dpi` (bawaan 110). Menghasilkan satu PNG per halaman ditambah satu arsip ZIP.

---

## 9. Fitur Akun

### 9.1 Autentikasi

| Fitur | Keterangan |
| --- | --- |
| Daftar dengan surel | Surel, nama pengguna, dan sandi. Wajib menyetujui syarat |
| Masuk | Menerima surel atau nama pengguna |
| Keluar | Mengakhiri sesi dan menghapus kunci sesi |
| Lupa sandi | Mengirim tautan berumur satu jam |
| Atur ulang sandi | Token sekali pakai, sidik SHA-256 disimpan |
| Verifikasi surel | Token berumur tiga hari |
| Kirim ulang verifikasi | Tersedia bila surel belum terverifikasi |

Tidak ada autentikasi melalui penyedia identitas pihak ketiga. Hanya surel dan sandi.

### 9.2 Tombol lihat sandi

Setiap kolom sandi pada seluruh formulir memiliki ikon mata untuk menampilkan dan menyembunyikan sandi. Berlaku pada formulir masuk, daftar, ubah sandi, atur ulang sandi, dan kolom sandi dokumen pada alat PDF.

### 9.3 Mode tamu

Pengunjung tanpa akun dapat memakai seluruh alat. Kepemilikan pekerjaan diverifikasi melalui kunci sesi acak yang dibuat otomatis.

### 9.4 Pengaturan

| Halaman | Isi |
| --- | --- |
| Profil | Nama tampilan, institusi, jabatan, telepon, situs web, avatar, zona waktu |
| Sandi | Ubah sandi dengan verifikasi sandi lama |
| Tampilan | Tema terang, gelap, sistem. Bahasa Indonesia atau Inggris |
| Keamanan | Daftar sesi aktif, cabut sesi per perangkat |
| Privasi | Matikan pencatatan riwayat, hapus akun |

### 9.5 Validasi sandi

| Aturan | Ketentuan |
| --- | --- |
| Panjang minimum | 10 karakter |
| Kemiripan | Tidak boleh mirip nama, surel, atau nama pengguna |
| Sandi umum | Ditolak bila ada pada daftar 20.000 sandi paling umum |
| Seluruh angka | Ditolak |
| Kata terlarang | Ditolak bila memuat nama aplikasi atau pola berulang |

### 9.6 Hashing

Argon2id sebagai hasher utama, dengan PBKDF2-SHA256, PBKDF2-SHA1, dan scrypt sebagai cadangan.

---

## 10. Fitur Antarmuka

### 10.1 Halaman publik

| Halaman | Jalur |
| --- | --- |
| Beranda | `/` |
| Tentang | `/tentang/` |
| Kebijakan Privasi | `/privasi/` |
| Lisensi | `/lisensi/` |
| Indeks dokumentasi | `/dokumentasi/` |
| Detail dokumentasi | `/dokumentasi/<slug>/` |
| Peta situs | `/sitemap.xml` |
| Robots | `/robots.txt` |

### 10.2 Katalog dan pencarian

Katalog menampilkan 82 alat dalam tujuh kategori. Pencarian mencocokkan nama, ringkasan, dan kata kunci. Penyaringan per kategori tersedia. Alat unggulan ditampilkan pada bagian tersendiri.

### 10.3 Formulir yang dibangkitkan otomatis

Formulir setiap alat dirender dari deklarasi parameter pada registri. Jenis kendali yang didukung: teks, teks panjang, angka, pilihan, boolean, warna, rentang, dan unggah gambar. Parameter yang bergantung pada parameter lain hanya muncul bila syaratnya terpenuhi.

### 10.4 Halaman status

Kemajuan diperbarui otomatis melalui HTMX. Menampilkan persentase, pesan tahap, hitung mundur masa simpan, daftar berkas hasil, dan tombol unduh. Tersedia tombol hapus dan batal.

### 10.5 Pembaca dokumen

Gulir berkelanjutan, pencarian teks di seluruh dokumen, lompat ke halaman, perbesar dan perkecil, panel informasi dokumen, dan unduh berkas.

### 10.6 Penyunting dokumen

Menambahkan teks, gambar, dan bentuk pada halaman. Setiap penerapan menghasilkan pekerjaan baru, sehingga berkas asli tetap utuh.

### 10.7 Ruang kerja

Menyimpan dokumen pilihan secara permanen. Dilengkapi nama tampilan, catatan, label, dan penanda favorit.

### 10.8 Riwayat dan dasbor

Riwayat pekerjaan dan catatan aktivitas. Dasbor menampilkan ringkasan dan grafik per status, per alat, per kategori, dan empat belas hari terakhir.

### 10.9 Tema dan bahasa

Tema terang, gelap, dan mengikuti sistem, diterapkan sebelum halaman dirender agar tidak ada kedipan. Bahasa Indonesia dan Inggris melalui mekanisme terjemahan Django.

### 10.10 Aksesibilitas

Struktur judul yang berurutan, label pada setiap kendali formulir, penanda fokus yang terlihat, atribut `aria` pada komponen interaktif, dan kontras warna yang memadai pada kedua tema.

### 10.11 Aplikasi web progresif

Manifest tersedia, sehingga aplikasi dapat ditambahkan ke layar utama ponsel. Ikon 192 dan 512 piksel, ikon maskable, dan ikon Apple tersedia.

### 10.12 Halaman galat

Halaman khusus untuk 403, 404, 429, dan 500, ditulis dalam bahasa Indonesia dengan navigasi kembali.

---

## 11. Fitur Keamanan

| Fitur | Keterangan |
| --- | --- |
| Proteksi CSRF | Seluruh permintaan yang mengubah keadaan |
| Kebijakan keamanan konten | Membatasi sumber skrip, gaya, gambar, dan bingkai |
| Validasi tanda tangan berkas | Memeriksa 16 byte pertama terhadap ekstensi |
| Nama berkas acak | Berkas disimpan dengan UUID, bukan nama asli |
| Pemeriksaan kepemilikan | Setiap akses ke pekerjaan dan berkas |
| Penolakan dengan 404 | Objek milik orang lain tidak dapat dibedakan dari objek tidak ada |
| Pembatasan laju | Per alamat IP, lima kategori |
| Pembersihan parameter rahasia | Sandi dokumen dihapus setelah pemrosesan |
| Direktori kerja terisolasi | Dibuat per pekerjaan, dihapus pada blok `finally` |
| Tanpa eksekusi shell | Seluruh pemanggilan program luar memakai daftar argumen |
| HSTS pada produksi | Satu tahun, termasuk subdomain, siap preload |
| Cookie aman | `HttpOnly`, `SameSite=Lax`, `Secure` pada produksi |
| Verifikasi keluaran | Berkas hasil diperiksa, bukan hanya dipercaya |
| Pencatatan audit | Peristiwa keamanan tercatat tanpa data sensitif |

Rincian lengkap ada pada [Dokumentasi Keamanan](DOKUMENTASI_KEAMANAN.md).

---

## 12. Fitur Operasional

| Fitur | Keterangan |
| --- | --- |
| Tiga mode antrean | `langsung`, `sebaris`, `seleri` |
| Pekerja Celery | Skala horizontal untuk pemrosesan |
| Penjadwal Celery | Pembersihan dan penandaan pekerjaan macet otomatis |
| Pemeriksaan kesehatan | `/kesehatan/` untuk pemantauan otomatis |
| Perintah `periksa_mesin` | Laporan ketersediaan program luar dan pustaka |
| Perintah `bersihkan_pekerjaan` | Pembersihan manual dengan mode uji |
| Perintah `isi_data_contoh` | Data demonstrasi beserta pekerjaan nyata |
| Docker Compose | Enam layanan siap jalan |
| Konfigurasi Nginx | HTTP untuk percobaan, TLS untuk produksi |
| Skrip masuk kontainer | Menunggu basis data, migrasi, kumpulkan aset |
| Log berputar | 10 MB dengan lima cadangan |
| Dukungan Redis | Untuk antrean, hasil tugas, dan cache bersama |

---

## 13. Fitur Dokumentasi

Tujuh belas dokumen berbahasa Indonesia, dapat dibaca langsung pada `/dokumentasi/`:

| Dokumen | Isi |
| --- | --- |
| Ikhtisar Proyek | Gambaran umum dan cara memulai |
| Panduan Instalasi | Pemasangan per sistem operasi |
| Panduan Pengembangan | Konvensi kode dan alur menambah alat |
| Arsitektur Sistem | Aliran data dan keputusan teknis |
| Struktur Proyek | Peta berkas lengkap |
| Dokumentasi Basis Data | Skema tiga belas tabel dan indeks |
| Dokumentasi API | Titik akhir JSON dan bentuk balasannya |
| Dokumentasi Keamanan | Model ancaman dan mekanisme perlindungan |
| Kebijakan Privasi | Data yang diproses dan hak pengguna |
| Panduan Pengguna | Cara memakai setiap alat |
| Panduan Administrator | Perintah, pengawasan, penanganan masalah |
| Panduan Deployment | Docker dan pemasangan manual |
| Panduan Pengujian | 191 uji dan cara menulis uji yang benar |
| Panduan Kontribusi | Aturan pengiriman perubahan |
| Daftar Fitur | Dokumen ini |
| Catatan Perubahan | Riwayat versi |
| Matriks Kelengkapan Fitur | Status jujur setiap kemampuan |

---

## 14. Yang Tidak Termasuk

Agar tidak ada kesan berlebihan, berikut hal yang tidak disediakan versi 1.0.0:

- API publik dengan token akses untuk integrasi pihak ketiga
- Autentikasi dua faktor
- Masuk melalui penyedia identitas pihak ketiga
- Kolaborasi waktu nyata antar pengguna
- Penyimpanan objek seperti S3, berkas disimpan pada sistem berkas lokal
- Pemindaian antivirus pada unggahan
- Aplikasi seluler khusus, antarmuka web sudah menyesuaikan ukuran layar
- Pembatalan paksa pada pekerjaan yang sudah berjalan
- Tanda tangan digital dengan verifikasi rantai kepercayaan ke otoritas sertifikat publik
- Redaksi yang mempertahankan teks lain pada halaman yang sama
- Konversi Office tanpa LibreOffice
- OCR tanpa Tesseract

---

## 15. Bacaan Lanjutan

- [Matriks Kelengkapan Fitur](MATRIKS_KELENGKAPAN_FITUR.md) untuk status nyata setiap kemampuan
- [Panduan Pengguna](PANDUAN_PENGGUNA.md) untuk cara memakai alat
- [Catatan Perubahan](CHANGELOG.md) untuk riwayat versi
- [Arsitektur Sistem](ARSITEKTUR_SISTEM.md) untuk cara kerja di balik fitur
