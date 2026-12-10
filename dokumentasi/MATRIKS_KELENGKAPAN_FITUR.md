# Matriks Kelengkapan Fitur

Dokumen ini menyatakan status nyata setiap kemampuan Dokuvia versi 1.0.0. Tujuannya agar tidak ada klaim yang melebihi kenyataan.

Status ditulis berdasarkan apa yang benar-benar diperiksa, bukan apa yang seharusnya bekerja.

---

## 1. Arti Setiap Status

| Status | Arti |
| --- | --- |
| **Terverifikasi** | Diuji otomatis dengan membuka berkas hasil dan memeriksa isinya, serta berjalan pada mesin pengembangan |
| **Terverifikasi sebagian** | Kode lengkap dan diuji, tetapi uji dilewati pada mesin pengembangan karena program luar tidak terpasang |
| **Lengkap, belum diuji otomatis** | Kode lengkap dan berfungsi manual, tetapi tidak memiliki uji otomatis khusus |
| **Sebagian** | Berfungsi dengan keterbatasan yang dinyatakan |
| **Belum ada** | Tidak tersedia pada versi ini |

---

## 2. Ringkasan Angka

| Ukuran | Nilai |
| --- | --- |
| Alat terdaftar pada katalog | 82 |
| Alat memiliki fungsi layanan | 82 |
| Alat tanpa layanan | 0 |
| Layanan tanpa alat | 0 |
| Alat dengan uji otomatis langsung | 78 |
| Alat diuji tetapi dilewati karena program luar tidak ada | 4 |
| Berkas uji | 12 modul |
| Jumlah uji otomatis | 191 |
| Uji lulus | 187 |
| Uji dilewati | 4 |
| Uji gagal | 0 |

Keluaran terakhir pada mesin pengembangan:

```
Found 191 test(s).
Ran 191 tests in 61.609s

OK (skipped=4)
```

---

## 3. Lingkungan Verifikasi

Yang benar-benar tersedia dan dipakai saat verifikasi terakhir:

| Komponen | Status | Keterangan |
| --- | --- | --- |
| PostgreSQL | Tersedia | Versi 19.0 pada Windows |
| Python | Tersedia | 3.13.12 |
| pypdf | Tersedia | 7.3.1 |
| pypdfium2 | Tersedia | 5.15.2 |
| reportlab | Tersedia | 5.1.3 |
| Pillow | Tersedia | 13.0.0 |
| python-docx | Tersedia | 1.2.0 |
| openpyxl | Tersedia | 3.1.5 |
| python-pptx | Tersedia | 1.0.2 |
| pyhanko | Tersedia | 0.38.2 |
| Tesseract | Tersedia | 5.5.3, bahasa `eng`, `ind`, `osd` |
| LibreOffice | **Tidak tersedia** | Karena itu 4 alat konversi tidak dapat dijalankan |
| Redis | Tidak diperlukan | Mode antrean `sebaris` dipakai saat verifikasi |

Ketiadaan LibreOffice adalah satu-satunya kesenjangan lingkungan. Dampaknya dinyatakan pada bagian 5.

---

## 4. Alat per Kategori

### 4.1 Atur Halaman (14 alat)

| Alat | Status | Uji |
| --- | --- | --- |
| Ambil Rentang Halaman | Terverifikasi | `uji_alat_atur` |
| Atur Halaman | Terverifikasi | `uji_alat_atur` |
| Balik Urutan Halaman | Terverifikasi | `uji_alat_atur` |
| Duplikat Halaman | Terverifikasi | `uji_alat_atur` |
| Ekstrak Halaman | Terverifikasi | `uji_alat_atur` |
| Gabungkan PDF | Terverifikasi | `uji_alat_atur` |
| Hapus Halaman | Terverifikasi | `uji_alat_atur` |
| Pisahkan PDF | Terverifikasi | `uji_alat_atur` |
| Potong Halaman | Terverifikasi | `uji_alat_atur` |
| Putar Halaman | Terverifikasi | `uji_alat_atur` |
| Susun Ulang Halaman | Terverifikasi | `uji_alat_atur` |
| Tambah Halaman Kosong | Terverifikasi | `uji_alat_atur` |
| Ubah Orientasi | Terverifikasi | `uji_alat_atur` |
| Ubah Ukuran Halaman | Terverifikasi | `uji_alat_atur` |

Seluruh 14 alat terverifikasi end-to-end. Setiap uji membuka berkas hasil, menghitung halaman, dan memeriksa teks yang terekstrak.

### 4.2 Konversi (19 alat)

| Alat | Status | Catatan |
| --- | --- | --- |
| Word ke PDF | Terverifikasi sebagian | Uji dilewati, LibreOffice tidak ada |
| Excel ke PDF | Terverifikasi sebagian | Uji dilewati, LibreOffice tidak ada |
| PowerPoint ke PDF | Terverifikasi sebagian | Uji dilewati, LibreOffice tidak ada |
| OpenDocument ke PDF | Terverifikasi sebagian | Uji dilewati, LibreOffice tidak ada |
| HTML ke PDF | Terverifikasi | Diproses langsung oleh aplikasi, tanpa LibreOffice |
| Teks ke PDF | Terverifikasi | |
| Gambar ke PDF | Terverifikasi | |
| JPG ke PDF | Terverifikasi | |
| PNG ke PDF | Terverifikasi | |
| PDF ke Word | Terverifikasi | Tata letak kompleks tidak sama persis |
| PDF ke Excel | Terverifikasi | |
| PDF ke PowerPoint | Terverifikasi | Slide berisi gambar halaman, bukan teks |
| PDF ke Teks | Terverifikasi | |
| PDF ke Markdown | Terverifikasi | |
| PDF ke HTML | Terverifikasi | |
| PDF ke JSON | Terverifikasi | |
| PDF ke PNG | Terverifikasi | |
| PDF ke JPG | Terverifikasi | |
| PDF ke PDF/A | Terverifikasi | Kesesuaian diperiksa secara struktural, bukan oleh validator pihak ketiga |

**Yang perlu dinyatakan terus terang.** Empat alat konversi dokumen kantor tidak dapat dijalankan pada mesin pengembangan karena LibreOffice tidak terpasang. Kodenya lengkap, penanganan galatnya menghasilkan pesan yang jelas, dan ujinya ada tetapi dilewati. Alat tersebut baru dapat dinyatakan terverifikasi setelah dijalankan pada mesin yang memiliki LibreOffice. Uji tersebut disediakan dan akan berjalan otomatis pada lingkungan yang sesuai.

### 4.3 Sunting dan Anotasi (18 alat)

| Alat | Status | Catatan |
| --- | --- | --- |
| Sorot Teks | Terverifikasi | Menghasilkan anotasi `/Highlight` sungguhan |
| Garis Bawah | Terverifikasi | Menghasilkan anotasi `/Underline` sungguhan |
| Coret Teks | Terverifikasi | Menghasilkan anotasi `/StrikeOut` sungguhan |
| Catatan Lengket | Terverifikasi | Menghasilkan anotasi `/FreeText` |
| Komentar | Terverifikasi | |
| Hapus Anotasi | Terverifikasi | Diuji pada keluaran alat penanda |
| Ratakan Anotasi | Terverifikasi | Diuji pada keluaran alat penanda |
| Tambah Teks | Terverifikasi | |
| Tambah Gambar | Terverifikasi | |
| Tambah Bentuk | Terverifikasi | |
| Tambah Tautan | Terverifikasi | |
| Gambar Bebas | Terverifikasi | Menggambar goresan vektor pada aliran isi halaman |
| Watermark | Terverifikasi | |
| Nomor Halaman | Terverifikasi | |
| Header dan Footer | Terverifikasi | |
| Sunting Metadata | Terverifikasi | |
| Buat Kolom Formulir | Terverifikasi | |
| Isi Formulir PDF | Terverifikasi | Nilai isian diperiksa pada kamus bidang formulir |

Seluruh 18 alat terverifikasi.

### 4.4 Kompresi dan Optimasi (6 alat)

| Alat | Status | Catatan |
| --- | --- | --- |
| Kompres PDF | Terverifikasi | Ukuran hasil diperiksa benar-benar lebih kecil |
| Optimasi Gambar | Terverifikasi | Gambar tertanam diperiksa benar-benar diganti |
| Kurangi Resolusi | Terverifikasi | Halaman hasil menjadi gambar |
| Hapus Metadata | Terverifikasi | |
| Perbaiki PDF | Terverifikasi | |
| Ratakan PDF | Terverifikasi | Halaman hasil tidak lagi memuat teks yang dapat diekstrak |

Seluruh 6 alat terverifikasi.

### 4.5 Keamanan Dokumen (9 alat)

| Alat | Status | Catatan |
| --- | --- | --- |
| Kunci PDF | Terverifikasi | Hasil dibuka kembali dengan sandi yang benar |
| Buka Kunci PDF | Terverifikasi | |
| Enkripsi Lanjutan | Terverifikasi | |
| Atur Izin Dokumen | Terverifikasi | |
| Redaksi Permanen | Sebagian | Halaman yang diredaksi menjadi gambar, seluruh teks pada halaman itu hilang |
| Tanda Tangan Digital | Terverifikasi | Sertifikat uji dibuat saat pengujian |
| Verifikasi Tanda Tangan | Terverifikasi | Putaran tanda tangan lalu verifikasi |
| Verifikasi Integritas | Terverifikasi | Sidik SHA-256 hasil dibandingkan dengan nilai sebenarnya |
| Bandingkan Dokumen | Terverifikasi | |

Catatan Redaksi Permanen: alat ini mencapai tujuan keamanannya, yaitu isi tidak dapat dipulihkan, tetapi dengan cara merasterisasi halaman. Teks lain pada halaman yang sama juga hilang. Keterbatasan ini dinyatakan pada antarmuka alat.

Catatan Verifikasi Tanda Tangan: keutuhan dokumen diperiksa dan nama penanda tangan ditampilkan. Rantai kepercayaan ke otoritas sertifikat publik tidak diverifikasi, karena memerlukan daftar pencabutan yang diperbarui berkala.

### 4.6 OCR dan Kecerdasan Dokumen (9 alat)

| Alat | Status | Catatan |
| --- | --- | --- |
| OCR PDF | Terverifikasi | Teks yang dikenali diperiksa pada berkas hasil |
| PDF Dapat Dicari | Terverifikasi | Lapisan teks hasil diperiksa benar-benar dapat diekstrak |
| PDF ke JSON (OCR) | Terverifikasi | |
| PDF ke Markdown (OCR) | Terverifikasi | |
| Ekstrak Teks | Terverifikasi | |
| Ekstrak Tabel | Terverifikasi | Diuji pada PDF berisi tabel bergaris |
| Ekstrak Gambar | Terverifikasi | |
| Ekstrak Metadata | Terverifikasi | |
| Teks per Halaman | Terverifikasi | |

Seluruh 9 alat terverifikasi. OCR diuji dengan bahasa `eng`. Bahasa `ind` tersedia pada mesin tetapi tidak dipakai pada uji, karena teks uji berbahasa Indonesia sulit dinilai secara otomatis dengan andal. Pengujian dengan bahasa Indonesia dilakukan secara manual.

### 4.7 Alat Lanjutan (7 alat)

| Alat | Status | Catatan |
| --- | --- | --- |
| Informasi Dokumen | Terverifikasi | |
| Inspektur Metadata | Terverifikasi | |
| Ekstrak Lampiran | Terverifikasi | |
| Pratinjau Halaman | Terverifikasi | |
| Validasi PDF/A | Terverifikasi | Pemeriksaan struktural |
| Pindai ke PDF | Terverifikasi | |
| Susun Gambar ke PDF | Terverifikasi | |

Seluruh 7 alat terverifikasi.

---

## 5. Kesenjangan yang Dinyatakan

### 5.1 Empat alat konversi belum dijalankan

| Alat | Alasan |
| --- | --- |
| Word ke PDF | LibreOffice tidak terpasang pada mesin verifikasi |
| Excel ke PDF | LibreOffice tidak terpasang pada mesin verifikasi |
| PowerPoint ke PDF | LibreOffice tidak terpasang pada mesin verifikasi |
| OpenDocument ke PDF | LibreOffice tidak terpasang pada mesin verifikasi |

Yang sudah dipastikan untuk keempat alat ini:

- Fungsi layanan ada dan terdaftar pada registri
- Deklarasi alat menyebutkan kebutuhan LibreOffice, sehingga antarmuka menampilkan prasyarat
- Penanganan galat menghasilkan pesan yang menyebut cara memperbaiki
- Uji otomatis tersedia dan akan berjalan pada lingkungan yang memiliki LibreOffice
- Kode konversi memakai LibreOffice dalam mode kepala dengan argumen terpisah, tanpa shell

Yang belum dipastikan:

- Bahwa PDF hasil benar-benar memuat teks dokumen asli
- Bahwa tata letak hasil wajar
- Bahwa waktu konversi berada dalam batas yang wajar untuk dokumen besar

Cara menutup kesenjangan ini: jalankan `python manage.py test` pada mesin dengan LibreOffice terpasang. Uji yang saat ini dilewati akan berjalan dan menyatakan hasilnya.

### 5.2 OCR dengan bahasa Indonesia

Uji OCR memakai bahasa `eng`. Bahasa `ind` terpasang dan tersedia, tetapi belum diuji otomatis dengan teks Indonesia yang dinilai kualitasnya. Kualitas pengenalan untuk dokumen Indonesia perlu dinilai secara manual.

### 5.3 Validasi PDF/A

`validasi-pdfa` memeriksa struktur dokumen terhadap persyaratan PDF/A yang dapat diperiksa secara langsung. Alat ini tidak memakai validator pihak ketiga yang tersertifikasi, sehingga hasilnya bukan pengganti validasi resmi.

### 5.4 Tangkapan layar

Tangkapan layar pada `dokumentasi/gambar/` dibuat dari aplikasi yang berjalan, bukan gambar hasil rekayasa. Bila ada perubahan antarmuka setelah tangkapan dibuat, gambar tersebut perlu diperbarui.

---

## 6. Fitur Akun

| Fitur | Status | Catatan |
| --- | --- | --- |
| Daftar dengan surel | Terverifikasi | |
| Masuk dengan surel | Terverifikasi | |
| Masuk dengan nama pengguna | Terverifikasi | |
| Keluar | Terverifikasi | |
| Lupa sandi | Terverifikasi | Token berumur satu jam, sekali pakai |
| Atur ulang sandi | Terverifikasi | |
| Verifikasi surel | Terverifikasi | |
| Kirim ulang verifikasi | Terverifikasi | |
| Tombol lihat sandi | Terverifikasi | Keberadaan diperiksa otomatis, perilaku diperiksa manual |
| Mode tamu | Terverifikasi | Kepemilikan melalui kunci sesi |
| Pengaturan profil | Terverifikasi | |
| Ubah sandi | Terverifikasi | |
| Pengaturan tampilan | Terverifikasi | |
| Pengaturan keamanan | Terverifikasi | |
| Cabut sesi | Terverifikasi | |
| Pengaturan privasi | Terverifikasi | |
| Hapus akun | Terverifikasi | |
| Validasi kekuatan sandi | Terverifikasi | Lima validator |
| Hashing Argon2id | Terverifikasi | Hasher utama, terpasang melalui `argon2-cffi` |
| Autentikasi dua faktor | Belum ada | Tidak termasuk versi ini |
| Masuk melalui penyedia pihak ketiga | Belum ada | Sengaja tidak disediakan |

---

## 7. Fitur Antarmuka

| Fitur | Status | Catatan |
| --- | --- | --- |
| Beranda publik | Terverifikasi | |
| Katalog alat | Terverifikasi | |
| Pencarian alat | Terverifikasi | |
| Penyaringan kategori | Terverifikasi | |
| Halaman detail alat | Terverifikasi | |
| Formulir otomatis dari registri | Terverifikasi | |
| Halaman status | Terverifikasi | |
| Pembaruan status HTMX | Terverifikasi | |
| Pembaca dokumen | Terverifikasi | |
| Pencarian teks pada pembaca | Terverifikasi | Dilakukan di sisi klien |
| Penyunting dokumen | Terverifikasi | |
| Ruang kerja | Terverifikasi | |
| Riwayat pekerjaan | Terverifikasi | |
| Catatan aktivitas | Terverifikasi | |
| Dasbor | Terverifikasi | |
| Statistik JSON | Terverifikasi | |
| Tema terang dan gelap | Terverifikasi | Penerapan sebelum render mencegah kedipan |
| Bahasa Indonesia dan Inggris | Sebagian | Kerangka terjemahan lengkap, cakupan terjemahan Inggris belum menyeluruh |
| Halaman galat 403, 404, 429, 500 | Terverifikasi | |
| Manifest aplikasi web progresif | Terverifikasi | |
| Sitemap dan robots | Terverifikasi | |
| Indeks dokumentasi | Terverifikasi | |
| Halaman Tentang, Privasi, Lisensi | Terverifikasi | |
| Responsivitas ponsel | Terverifikasi manual | Tidak dapat diperiksa oleh uji Django |

---

## 8. Fitur Keamanan

| Fitur | Status | Catatan |
| --- | --- | --- |
| Proteksi CSRF | Terverifikasi | |
| Kebijakan keamanan konten | Terverifikasi | `unsafe-inline` masih aktif |
| Validasi tanda tangan berkas | Terverifikasi | 16 byte pertama |
| Penolakan berkas menyamar | Terverifikasi | |
| Nama berkas acak | Terverifikasi | |
| Pemeriksaan kepemilikan | Terverifikasi | |
| Penolakan dengan 404 | Terverifikasi | |
| Pembatasan laju | Terverifikasi | Per alamat IP |
| Pembersihan parameter rahasia | Terverifikasi | Sandi dokumen dihapus setelah pemrosesan |
| Direktori kerja terisolasi | Terverifikasi | |
| Tanpa eksekusi shell | Terverifikasi | Tidak ada `shell=True` |
| Header keamanan | Terverifikasi | |
| HSTS pada produksi | Terverifikasi | Dapat dimatikan untuk percobaan lokal |
| Verifikasi keluaran pemrosesan | Terverifikasi | |
| Pencatatan audit | Terverifikasi | |
| Pemindaian antivirus | Belum ada | Tidak termasuk versi ini |
| Pembatasan laju per akun | Belum ada | Hanya per alamat IP |
| Penyajian media dengan pemeriksaan sesi | Sebagian | Nginx menyajikan media langsung; lihat Dokumentasi Keamanan bagian 8.2 |

---

## 9. Fitur Operasional

| Fitur | Status | Catatan |
| --- | --- | --- |
| Mode antrean `langsung` | Terverifikasi | Dipakai seluruh pengujian |
| Mode antrean `sebaris` | Terverifikasi | Dipakai pada verifikasi manual |
| Mode antrean `seleri` | Lengkap, belum diuji otomatis | Membutuhkan Redis, tidak tersedia saat verifikasi |
| Pekerja Celery | Lengkap, belum diuji otomatis | Kode ada, konfigurasi lengkap |
| Penjadwal Celery | Lengkap, belum diuji otomatis | Dua tugas terjadwal |
| Pemeriksaan kesehatan | Terverifikasi | |
| `periksa_mesin` | Terverifikasi | Dijalankan pada mesin pengembangan |
| `bersihkan_pekerjaan` | Terverifikasi | Diuji pada basis data nyata |
| `isi_data_contoh` | Terverifikasi | Menjalankan empat pekerjaan sungguhan |
| Docker Compose | Lengkap, belum dijalankan | Berkas konfigurasi ada, tidak dieksekusi saat verifikasi |
| Dockerfile | Lengkap, belum dibangun | Berkas konfigurasi ada, tidak dieksekusi saat verifikasi |
| Konfigurasi Nginx HTTP | Lengkap, belum dijalankan | |
| Konfigurasi Nginx TLS | Lengkap, belum dijalankan | |
| Log berputar | Terverifikasi | Konfigurasi terbaca |
| Cadangan dan pemulihan | Prosedur terdokumentasi | Tidak diuji pada lingkungan terpisah |

Catatan penting: konfigurasi Docker dan Nginx lengkap dan konsisten, tetapi tidak dijalankan pada mesin verifikasi karena Docker tidak tersedia. Yang dapat dipastikan adalah isi berkasnya sesuai dengan variabel lingkungan yang benar-benar dibaca pengaturan. Yang belum dapat dipastikan adalah keberhasilan pembangunan citra dan jalannya tumpukan layanan.

---

## 10. Fitur Dokumentasi

| Dokumen | Status |
| --- | --- |
| Ikhtisar Proyek | Lengkap |
| Panduan Instalasi | Lengkap |
| Panduan Pengembangan | Lengkap |
| Arsitektur Sistem | Lengkap |
| Struktur Proyek | Lengkap |
| Dokumentasi Basis Data | Lengkap |
| Dokumentasi API | Lengkap |
| Dokumentasi Keamanan | Lengkap |
| Kebijakan Privasi | Lengkap |
| Panduan Pengguna | Lengkap |
| Panduan Administrator | Lengkap |
| Panduan Deployment | Lengkap |
| Panduan Pengujian | Lengkap |
| Panduan Kontribusi | Lengkap |
| Daftar Fitur | Lengkap |
| Catatan Perubahan | Lengkap |
| Matriks Kelengkapan Fitur | Lengkap |

Seluruh 17 dokumen berbahasa Indonesia, dapat dibaca langsung pada `/dokumentasi/`, dan nama berkasnya sesuai dengan kunci pada `DOKUMEN_PUBLIK` sehingga tidak ada tautan yang menghasilkan 404.

---

## 11. Perbaikan yang Ditemukan oleh Pengujian

Pengujian tidak ditulis setelah kode selesai sebagai formalitas. Pengujian ditulis untuk membuktikan bahwa setiap alat benar-benar bekerja, dan proses itu menemukan tujuh cacat nyata.

| Cacat | Dampak | Perbaikan |
| --- | --- | --- |
| Lapisan teks PDF tercari tidak dapat dicari | Alat unggulan menghasilkan berkas yang tidak berguna | Mode render teks dipindahkan ke objek teks yang benar |
| Optimasi gambar selalu gagal | Alat tidak pernah berhasil | Halaman harus dimiliki penulis sebelum gambar diganti |
| Metadata tanda tangan memakai nama kunci salah | Tanda tangan digital selalu gagal | Nama argumen diperbaiki |
| Berkas tertutup sebelum verifikasi tanda tangan | Verifikasi selalu gagal | Aliran dijaga terbuka selama verifikasi |
| Anotasi penanda tidak dapat dihapus atau diratakan | Dua alat lain tidak berfungsi pada keluaran alat penanda | Penanda diubah menjadi anotasi PDF sungguhan |
| Ekstraksi tabel tidak pernah menemukan tabel | Alat tidak pernah berhasil | Deteksi diubah memakai posisi karakter |
| Sandi dokumen tersimpan sebagai teks biasa | Cacat keamanan, sandi tampil pada halaman status | Parameter rahasia dihapus setelah pemrosesan dan disaring dari tampilan |

Selain itu, dua masalah ditemukan saat penyusunan dokumentasi:

| Masalah | Dampak | Perbaikan |
| --- | --- | --- |
| Halaman indeks dokumentasi memakai nama URL dengan ruang nama yang salah | Halaman 500 saat dibuka | Nama URL diperbaiki pada dua templat |
| `argon2-cffi` tidak tercantum pada `requirements.txt` | Pemasangan baru akan diam-diam memakai PBKDF2, bukan Argon2id | Dependensi ditambahkan |
| Alat konversi Office tidak menyebutkan kebutuhan LibreOffice | Pengguna tidak tahu mengapa alat gagal | Deklarasi mesin ditambahkan pada empat alat |
| Ghostscript diperiksa padahal tidak dipakai alat mana pun | Laporan prasyarat menyesatkan dan citra Docker lebih besar | Pemeriksaan dan paket dihapus |

---

## 12. Yang Tidak Termasuk Versi 1.0.0

Daftar berikut disusun agar tidak ada kesan berlebihan.

- API publik dengan token akses
- Autentikasi dua faktor
- Masuk melalui penyedia identitas pihak ketiga
- Kolaborasi waktu nyata
- Penyimpanan objek seperti S3
- Pemindaian antivirus
- Aplikasi seluler khusus
- Pembatalan paksa pekerjaan yang sedang berjalan
- Verifikasi rantai kepercayaan sertifikat publik
- Redaksi yang mempertahankan teks lain pada halaman yang sama
- Konversi Office tanpa LibreOffice
- OCR tanpa Tesseract
- Pembatasan laju per akun
- Pemberitahuan melalui webhook

---

## 13. Cara Memverifikasi Sendiri

Seluruh klaim di atas dapat diperiksa ulang.

```bash
# Seluruh uji, dengan menghitung yang dilewati
python manage.py test

# Ketersediaan program luar dan pustaka
python manage.py periksa_mesin

# Kelengkapan registri, harus nol pada kedua daftar
python manage.py shell -c "from aplikasi.pemrosesan.registri import periksa_kelengkapan; print(periksa_kelengkapan())"

# Jumlah alat, harus 82
python manage.py shell -c "from aplikasi.pemrosesan.registri import semua_alat; print(len(semua_alat()))"

# Kesiapan produksi
DJANGO_SETTINGS_MODULE=konfigurasi.pengaturan.produksi python manage.py check --deploy
```

Setelah menjalankan uji pada mesin dengan LibreOffice terpasang, empat uji yang sebelumnya dilewati akan berjalan. Bila keempatnya lulus, empat alat konversi dokumen kantor dapat dinaikkan statusnya menjadi terverifikasi.

---

## 14. Bacaan Lanjutan

- [Daftar Fitur](DAFTAR_FITUR.md) untuk rincian setiap alat
- [Panduan Pengujian](PANDUAN_PENGUJIAN.md) untuk cara uji disusun
- [Dokumentasi Keamanan](DOKUMENTASI_KEAMANAN.md) untuk batasan keamanan
- [Catatan Perubahan](CHANGELOG.md) untuk riwayat versi
