# Catatan Perubahan

Semua perubahan penting pada Dokuvia dicatat di sini.

Format mengikuti [Keep a Changelog](https://keepachangelog.com/id/1.1.0/). Versi mengikuti [Semantic Versioning](https://semver.org/lang/id/).

---

## [Belum Dirilis]

Belum ada perubahan setelah versi 1.0.0.

---

## [1.0.0] - 2026-12-10

Rilis pertama. Seluruh kemampuan inti lengkap dan diuji.

### Ditambahkan

**Mesin pemrosesan**

- Registri alat deklaratif sebagai satu sumber kebenaran untuk 82 alat
- Objek konteks pemrosesan yang mengisolasi setiap pekerjaan pada direktori sementara sendiri
- Tiga mode antrean: `langsung` untuk pengujian, `sebaris` tanpa Redis, `seleri` untuk produksi
- Pemrosesan otomatis ke `sebaris` bila broker Celery tidak dapat dihubungi
- Verifikasi keluaran: berkas hasil diperiksa, bukan hanya dipercaya
- Pembuatan arsip ZIP otomatis bila hasil lebih dari satu berkas
- Pembersihan direktori kerja pada blok `finally`, termasuk ketika gagal

**Alat pemrosesan dokumen, 82 alat dalam tujuh kategori**

- Atur Halaman, 14 alat: gabung, pisah, ekstrak, hapus, putar, potong, susun ulang, balik urutan, duplikat, halaman kosong, orientasi, ukuran halaman
- Konversi, 19 alat: sembilan konversi ke PDF dan sepuluh konversi dari PDF
- Sunting dan Anotasi, 18 alat: penanda anotasi sungguhan, teks, gambar, bentuk, tautan, watermark, nomor halaman, header dan footer, formulir, metadata
- Kompresi dan Optimasi, 6 alat: kompres, optimasi gambar, kurangi resolusi, hapus metadata, perbaiki, ratakan
- Keamanan Dokumen, 9 alat: kunci, buka kunci, enkripsi AES-256, izin, redaksi, tanda tangan PAdES, verifikasi tanda tangan, verifikasi integritas, perbandingan
- OCR dan Kecerdasan Dokumen, 9 alat: OCR, PDF dapat dicari, JSON dan Markdown melalui OCR, ekstraksi teks, tabel, gambar, metadata, teks per halaman
- Alat Lanjutan, 7 alat: informasi dokumen, inspektur metadata, ekstrak lampiran, pratinjau halaman, validasi PDF/A, pindai ke PDF, susun gambar

**Akun dan autentikasi**

- Model pengguna kustom dengan surel sebagai pengenal masuk
- Backend autentikasi yang menerima surel maupun nama pengguna
- Hashing Argon2id sebagai hasher utama
- Lima validator kekuatan sandi, termasuk validator khusus proyek
- Alur lupa sandi lengkap dengan token sekali pakai berumur satu jam
- Verifikasi surel dengan token berumur tiga hari
- Tombol lihat sandi pada seluruh kolom sandi
- Mode tamu tanpa akun, terikat pada kunci sesi acak
- Pengaturan profil, sandi, tampilan, keamanan, dan privasi
- Daftar sesi aktif dengan kemampuan mencabut per perangkat
- Penghapusan akun beserta seluruh data terkait

**Antarmuka**

- Templat Django dengan HTMX untuk pembaruan sebagian dan Alpine.js build CSP
- Formulir alat yang dibangkitkan otomatis dari deklarasi parameter
- Pratinjau halaman untuk alat yang bekerja per halaman
- Halaman status dengan kemajuan langsung, hitung mundur, dan unduhan
- Pembaca dokumen dengan gulir berkelanjutan dan pencarian teks
- Penyunting dokumen untuk penambahan cepat
- Ruang kerja dengan label, catatan, dan favorit
- Riwayat pekerjaan dan catatan aktivitas
- Dasbor dengan grafik per status, per alat, per kategori, dan empat belas hari terakhir
- Tema terang, gelap, dan mengikuti sistem, diterapkan sebelum render
- Antarmuka bahasa Indonesia dan Inggris
- Halaman galat khusus untuk 403, 404, 429, dan 500
- Manifest aplikasi web progresif beserta ikon

**Keamanan**

- Validasi tanda tangan biner berkas, bukan hanya ekstensi
- Nama berkas penyimpanan acak, menutup path traversal
- Pemeriksaan kepemilikan pada setiap akses pekerjaan dan berkas
- Penolakan dengan 404 untuk objek milik pengguna lain
- Pembatasan laju per alamat IP dalam lima kategori
- Penghapusan sandi dokumen dari basis data setelah pemrosesan
- Penyaringan nilai rahasia dari halaman status
- Kebijakan keamanan konten dan header keamanan lengkap
- HSTS satu tahun dengan preload pada produksi
- Tanpa eksekusi shell pada seluruh pemanggilan program luar
- Catatan audit tanpa data sensitif

**Operasional**

- Perintah `periksa_mesin` untuk laporan prasyarat
- Perintah `bersihkan_pekerjaan` dengan mode uji dan pembersihan bertahap
- Perintah `isi_data_contoh` yang menjalankan pekerjaan sungguhan
- Aplikasi Celery dengan dua tugas terjadwal
- Pemeriksaan kesehatan pada `/kesehatan/` untuk pemantauan
- Dockerfile dua tahap dengan LibreOffice dan Tesseract
- Docker Compose enam layanan
- Konfigurasi Nginx untuk HTTP dan untuk TLS
- Log berputar pada produksi

**Pengujian**

- 191 uji otomatis dalam 12 modul
- Penjalan uji khusus yang menemukan berkas `uji_*.py`
- Pembuat berkas uji deterministik tanpa berkas biner di repositori
- Alat bantu yang menjalankan alat melalui mesin sungguhan
- Setiap uji yang menjalankan alat membuka berkas hasil dan memeriksa isinya

**Dokumentasi**

- 17 dokumen berbahasa Indonesia yang dapat dibaca dari aplikasi
- Berkas lisensi GNU AGPL-3.0 lengkap dengan tajuk hak cipta
- Berkas contoh variabel lingkungan yang sesuai dengan pengaturan sebenarnya

### Diperbaiki sebelum rilis

- Lapisan teks pada `pdf-tercari` tidak dapat dicari karena mode render diterapkan pada objek yang salah
- `optimasi-gambar` selalu gagal karena gambar diganti sebelum halaman dimiliki penulis
- `tanda-tangan-pdf` selalu gagal karena nama argumen metadata tidak sesuai
- `verifikasi-tanda-tangan` selalu gagal karena aliran berkas ditutup sebelum validasi
- `hapus-anotasi` dan `ratakan-anotasi` tidak berpengaruh pada keluaran alat penanda, karena penanda digambar sebagai vektor
- `ekstrak-tabel` tidak pernah menemukan tabel karena mengandalkan spasi ganda pada teks yang sudah dinormalisasi
- Sandi dokumen tersimpan sebagai teks biasa dan tampil pada halaman status
- Halaman indeks dokumentasi menghasilkan galat karena nama URL dengan ruang nama yang salah
- `argon2-cffi` tidak tercantum pada daftar dependensi sehingga Argon2id tidak pernah dipakai
- Empat alat konversi Office tidak menyebutkan kebutuhan LibreOffice
- Pemeriksaan Ghostscript dilaporkan padahal tidak dipakai alat mana pun

### Keamanan

- Sandi dokumen tidak lagi disimpan pada basis data setelah pemrosesan selesai
- Nilai parameter rahasia disaring dari halaman status
- Berkas yang menyamar sebagai format lain ditolak melalui pemeriksaan tanda tangan biner

### Diketahui terbatas

- Empat alat konversi dokumen kantor memerlukan LibreOffice, yang tidak tersedia pada mesin verifikasi
- Redaksi permanen merasterisasi halaman sehingga seluruh teks pada halaman itu hilang
- Konversi PDF ke Word tidak mempertahankan tata letak kompleks secara persis
- Konversi PDF ke PowerPoint menghasilkan slide berisi gambar halaman
- Nginx menyajikan berkas media tanpa memeriksa sesi
- Pembatasan laju hanya per alamat IP
- `unsafe-inline` masih aktif pada kebijakan keamanan konten
- Tidak ada pemindaian antivirus pada unggahan

---

## Jenis Perubahan yang Dicatat

| Judul | Isi |
| --- | --- |
| Ditambahkan | Kemampuan baru |
| Diubah | Perubahan pada kemampuan yang sudah ada |
| Ditinggalkan | Kemampuan yang akan dihapus |
| Dihapus | Kemampuan yang dihapus |
| Diperbaiki | Perbaikan cacat |
| Keamanan | Perubahan yang berkaitan dengan keamanan |
| Diketahui terbatas | Keterbatasan yang perlu diketahui pengguna |

---

## Cara Menulis Entri

Setiap entri ditulis dalam bahasa Indonesia, memakai bentuk imperatif, dan menjelaskan dampaknya bagi pengguna atau administrator. Hindari entri yang hanya menyebut nama berkas atau nomor commit.

Contoh entri yang baik:

```
- Perbaiki lapisan teks PDF tercari sehingga hasilnya dapat dicari
- Hapus sandi dokumen dari basis data setelah pemrosesan selesai
```

Contoh entri yang buruk:

```
- fix bug
- update ocr.py
- refactor
```

Untuk perubahan yang memengaruhi penyebaran, misalnya migrasi basis data atau variabel lingkungan baru, sebutkan langkah yang perlu diambil administrator.
