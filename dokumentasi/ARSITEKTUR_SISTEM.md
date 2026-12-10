# Arsitektur Sistem

Dokumen ini menjelaskan bagaimana Dokuvia disusun: lapisan aplikasi, aliran satu pekerjaan dari unggahan sampai unduhan, model antrean, dan keputusan teknis yang membentuknya.

---

## 1. Gambaran Umum

Dokuvia adalah aplikasi monolit Django dengan pemisahan tanggung jawab yang tegas di dalamnya. Tidak ada layanan mikro, tidak ada API terpisah, dan tidak ada frontend SPA. Semua permintaan masuk ke satu proses Django, sementara pekerjaan berat dipindahkan ke luar siklus permintaan melalui abstraksi antrean.

```
                        +-----------------------+
                        |       Peramban        |
                        |  HTML + HTMX + Alpine |
                        +-----------+-----------+
                                    |
                                    | HTTP
                                    v
                        +-----------------------+
                        |         Nginx         |
                        |  TLS, aset statis,    |
                        |  batas unggahan       |
                        +-----------+-----------+
                                    |
                                    v
                        +-----------------------+
                        |  Gunicorn + Django    |
                        |  tampilan, templat,   |
                        |  validasi, otorisasi  |
                        +-----+-----------+-----+
                              |           |
                    ORM       |           |  kirim pekerjaan
                              v           v
                  +-----------+--+   +----+-----------------+
                  |  PostgreSQL  |   |  Antrean pemrosesan  |
                  |  data, sesi, |   |  langsung/sebaris/   |
                  |  audit       |   |  seleri              |
                  +--------------+   +----+-----------------+
                                          |
                                          v
                                  +-------+------------------+
                                  |  Mesin pemrosesan        |
                                  |  pypdf, pdfium, reportlab|
                                  |  Tesseract, LibreOffice  |
                                  +-------+------------------+
                                          |
                                          v
                                  +-------+------------------+
                                  |  Penyimpanan berkas      |
                                  |  media/keluaran/<id>/    |
                                  +--------------------------+
```

---

## 2. Lapisan Aplikasi

Aplikasi Django dipecah per domain. Setiap aplikasi memiliki satu tanggung jawab dan tidak memanggil tampilan aplikasi lain secara langsung.

| Aplikasi | Tanggung jawab |
| --- | --- |
| `inti` | Beranda publik, halaman Tentang, Privasi, Lisensi, Dokumentasi, penangan galat, sitemap, robots, pemeriksaan kesehatan, model bersama seperti audit dan konfigurasi sistem |
| `akun` | Pengguna kustom, pendaftaran, masuk, keluar, lupa sandi, atur ulang sandi, verifikasi surel, pengaturan profil, keamanan, tampilan, privasi, penghapusan akun |
| `alat_pdf` | Katalog alat, pencarian, penyaringan kategori, halaman detail alat, penanganan unggahan dan pembuatan pekerjaan |
| `pemrosesan` | Registri alat, mesin pemrosesan, konteks pemrosesan, antrean, penyimpanan hasil, halaman status, unduhan, pembatalan |
| `pembaca_pdf` | Pembaca dokumen: render halaman ke gambar, pencarian teks, informasi dokumen |
| `penyunting_pdf` | Penyunting ringan: tambah teks, gambar, bentuk, lalu terapkan sebagai pekerjaan baru |
| `ruang_kerja` | Koleksi dokumen tersimpan milik pengguna, label, favorit |
| `riwayat` | Riwayat pekerjaan dan catatan aktivitas |
| `notifikasi` | Pemberitahuan dalam aplikasi |
| `dasbor` | Ringkasan aktivitas pengguna dan data statistik untuk grafik |

Ketergantungan antar aplikasi dijaga satu arah. `pemrosesan` boleh membaca model dari `inti` dan `riwayat`. `alat_pdf` boleh memanggil `pemrosesan`. Tidak ada aplikasi yang memanggil tampilan aplikasi lain.

---

## 3. Aliran Satu Pekerjaan

Berikut urutan lengkap sejak pengguna menekan tombol proses sampai berkas hasil tersedia untuk diunduh.

### 3.1 Unggahan dan validasi

1. Pengguna membuka `/alat/<kode>/`. Tampilan membaca deklarasi `Alat` dari registri dan merender formulir secara otomatis dari daftar `parameter`. Tidak ada formulir yang ditulis tangan per alat.
2. Pengguna mengirim formulir ke titik akhir yang sama dengan metode POST.
3. Tampilan memvalidasi: jumlah berkas sesuai `minimal_berkas` dan `maksimal_berkas`, ekstensi dan tipe MIME sesuai `JENIS_MASUKAN`, ukuran per berkas di bawah `BATAS_UKURAN_BERKAS`, dan total unggahan di bawah `BATAS_TOTAL_UNGGAHAN`.
4. Setiap berkas diperiksa tanda tangannya, bukan hanya namanya. Berkas yang mengaku PDF tetapi isinya ZIP atau teks akan ditolak. Pemeriksaan ini membaca beberapa byte pertama dan mencocokkan dengan tanda tangan format yang diharapkan.
5. Parameter divalidasi terhadap deklarasi: wajib terisi, angka dalam rentang, pilihan ada pada daftar, warna berformat heksadesimal.

### 3.2 Pembuatan rekaman pekerjaan

1. Satu baris `PekerjaanPemrosesan` dibuat dengan status `menunggu`, `token_unduh` acak, dan `kedaluwarsa_pada` sesuai `MASA_SIMPAN_DOKUMEN_MENIT`.
2. Berkas masukan disimpan ke `media/masukan/<id-pekerjaan>/` dan dicatat sebagai `BerkasDokumen` dengan peran `masukan`, lengkap dengan sidik SHA-256 dan ukuran.
3. Pemilik pekerjaan ditentukan oleh pengguna yang masuk, atau oleh `kunci_tamu` pada sesi bila pengguna tidak masuk.

### 3.3 Pengiriman ke antrean

`kirim_ke_antrean()` membaca `MODE_ANTREAN` dan memilih salah satu dari tiga jalur:

| Mode | Perilaku | Dipakai untuk |
| --- | --- | --- |
| `langsung` | Pekerjaan dijalankan pada proses yang sama, sebelum balasan dikirim | Pengujian otomatis, memastikan hasil tersedia saat uji selesai |
| `sebaris` | Pekerjaan dikirim ke `ThreadPoolExecutor` di dalam proses web | Pengembangan dan penyebaran kecil tanpa Redis |
| `seleri` | Pekerjaan dikirim ke pekerja Celery melalui Redis | Penyebaran produksi dengan beberapa pekerja |

Bila mode `seleri` dipilih tetapi broker tidak dapat dihubungi, sistem mencatat peringatan dan jatuh ke mode `sebaris`. Pengguna tetap mendapat hasil, dan tidak ada pekerjaan yang hilang karena broker mati.

### 3.4 Eksekusi oleh mesin

`jalankan_pekerjaan()` melakukan hal berikut secara berurutan:

1. Membaca rekaman pekerjaan. Bila status sudah `selesai`, `gagal`, atau `dibatalkan`, fungsi berhenti tanpa melakukan apa pun. Ini membuat pemanggilan ulang aman.
2. Menandai pekerjaan sebagai `diproses` dan mencatat waktu mulai.
3. Membuat direktori kerja sementara melalui `tempfile.mkdtemp()` dengan awalan berisi ID pekerjaan.
4. Menyusun `KonteksPemrosesan` berisi rekaman pekerjaan, daftar berkas masukan, parameter, direktori kerja, direktori keluaran, dan fungsi pelapor kemajuan.
5. Memanggil fungsi layanan yang terdaftar untuk kode alat tersebut.
6. Memverifikasi bahwa layanan benar-benar menghasilkan berkas. Layanan yang selesai tanpa keluaran dianggap gagal, bukan berhasil.
7. Memindahkan setiap berkas hasil ke `media/keluaran/<id-pekerjaan>/`, menghitung sidik SHA-256, membaca jumlah halaman bila berkas PDF, dan mencatat `BerkasDokumen` dengan peran `keluaran`.
8. Bila hasil lebih dari satu berkas, membuat satu arsip ZIP tambahan agar pengguna dapat mengunduh semuanya sekaligus.
9. Menandai pekerjaan sebagai `selesai` beserta total ukuran, jumlah halaman terbanyak, dan pesan akhir dari layanan.
10. Menghapus direktori kerja sementara tanpa memedulikan keberhasilannya.
11. Menghapus nilai parameter rahasia dari rekaman pekerjaan.

### 3.5 Pemantauan status

Halaman status memakai HTMX untuk memuat ulang sebagian dirinya setiap beberapa detik. Ada dua titik akhir:

- `/pekerjaan/<id>/status/` mengembalikan potongan HTML untuk disisipkan ke halaman.
- `/pekerjaan/<id>/status.json` mengembalikan data mentah untuk pemakaian lain.

Kemajuan dilaporkan oleh layanan melalui `konteks.laporkan(persen, pesan)`. Nilai ini disimpan pada kolom `kemajuan` dan `pesan_status` sehingga dapat dibaca dari proses lain.

### 3.6 Unduhan

Unduhan melewati `/pekerjaan/<id>/unduh/<id-berkas>/`. Sebelum berkas dikirim, sistem memeriksa bahwa pekerjaan memang milik pengguna yang meminta, atau milik tamu dengan kunci sesi yang sama. Berkas dikirim sebagai `FileResponse` dengan nama asli dan tipe MIME yang tersimpan.

### 3.7 Pembersihan

Dua jalur pembersihan berjalan:

- Perintah `bersihkan_pekerjaan` menghapus pekerjaan yang melewati `kedaluwarsa_pada`, beserta berkas fisiknya.
- Tugas Celery `bersihkan_dokumen_kedaluwarsa` menjalankan pembersihan yang sama setiap lima menit pada penyebaran dengan Redis. Tugas `tandai_pekerjaan_macet` menandai pekerjaan yang berjalan lebih dari 30 menit sebagai gagal setiap sepuluh menit.

---

## 4. Pola Registri Deklaratif

Ini keputusan arsitektur paling menentukan pada proyek ini.

Alih-alih menulis satu tampilan, satu formulir, dan satu validasi untuk setiap dari 82 alat, setiap alat dideklarasikan sebagai data:

```python
Alat(
    kode="putar-halaman",
    nama="Putar Halaman",
    kategori="atur",
    masukan=("pdf",),
    parameter=(Parameter("sudut", "Sudut putar", jenis="pilihan", pilihan=(("90","90 derajat"),)),),
)
```

Dari satu deklarasi itu, sistem memperoleh:

- kartu pada katalog dan hasil pencarian
- halaman detail dengan formulir yang dirender otomatis
- validasi masukan yang seragam
- atribut `accept` pada kendali unggah
- jumlah berkas minimum dan maksimum
- kunci pembatas laju
- daftar prasyarat mesin yang harus diperiksa
- pemetaan ke fungsi layanan melalui `@daftarkan_layanan`

Konsekuensinya, menambah alat tidak menyentuh tampilan sama sekali. Ini juga yang membuat kelengkapan dapat diperiksa secara mekanis: `periksa_kelengkapan()` membandingkan jumlah alat terdaftar dengan jumlah layanan terdaftar dan melaporkan selisihnya.

Fungsi `periksa_registri()` pada `aplikasi/pemrosesan/registri.py` melaporkan dua jenis kesalahan:

- alat yang terdaftar tetapi tidak punya fungsi layanan
- layanan yang mendaftar dengan kode alat yang tidak ada pada katalog

---

## 5. Konteks Pemrosesan

Setiap fungsi layanan menerima satu objek `KonteksPemrosesan`. Objek ini adalah satu-satunya jalan bagi layanan untuk menyentuh dunia luar.

| Anggota | Kegunaan |
| --- | --- |
| `pekerjaan` | Rekaman pekerjaan, untuk membaca metadata dan menulis pesan |
| `berkas_masukan` | Daftar `BerkasDokumen` peran masukan, sudah terurut |
| `parameter` | Kamus parameter yang sudah divalidasi |
| `direktori_kerja` | Direktori sementara khusus pekerjaan ini |
| `direktori_keluaran` | Tempat layanan menulis hasil |
| `laporkan(persen, pesan)` | Melaporkan kemajuan |
| `buka_pdf(berkas)` | Membuka PDF masukan dengan penanganan galat yang seragam |
| `penulis_baru()` | Membuat `PdfWriter` baru |
| `simpan_pdf(penulis, nama)` | Menyimpan hasil dan mendaftarkannya sebagai keluaran |
| `tambah_keluaran(jalur, nama)` | Mendaftarkan berkas hasil non-PDF |
| `ada_keluaran` | Menandakan apakah layanan menghasilkan sesuatu |

Manfaat pola ini: layanan tidak perlu tahu di mana berkas disimpan, tidak perlu membuat direktori, tidak perlu menghapus berkas sementara, dan tidak dapat secara tidak sengaja meninggalkan berkas di disk. Semua itu diurus oleh mesin.

Pola ini juga yang membuat pengujian alat menjadi sederhana. Uji memanggil `jalankan_alat()` yang menjalankan alur lengkap melalui mesin sungguhan, lalu memeriksa isi berkas hasil. Tidak ada lapisan tiruan yang perlu dipalsukan.

---

## 6. Model Data Ringkas

Lima entitas inti membentuk seluruh alur:

```
Pengguna 1---N PekerjaanPemrosesan 1---N BerkasDokumen
                      |
                      +---N RiwayatAktivitas
                      |
BerkasDokumen 1---1 DokumenRuangKerja
```

- `PekerjaanPemrosesan` memakai UUID sebagai kunci utama sehingga ID tidak dapat ditebak berurutan.
- `BerkasDokumen` menyimpan `hash_sha256` sehingga isi berkas dapat diverifikasi ulang kapan saja.
- `DokumenRuangKerja` menunjuk satu berkas hasil yang disimpan pengguna, dengan nama tampilan, label, dan penanda favorit.
- Pemilik pekerjaan bersifat ganda: `pengguna` untuk pengguna terdaftar, `kunci_tamu` untuk tamu. Salah satu boleh kosong, tetapi tidak keduanya.

Rincian kolom ada di [Dokumentasi Basis Data](DOKUMENTASI_BASIS_DATA.md).

---

## 7. Keputusan Teknis dan Alasannya

**Mengapa Django Templates, bukan SPA.** Aplikasi ini pada dasarnya adalah kumpulan formulir dan halaman hasil. Django Templates dengan HTMX memberi interaktivitas yang dibutuhkan tanpa membangun lapisan API terpisah, tanpa duplikasi model, dan tanpa beban JavaScript awal yang besar. Waktu muat halaman tetap di bawah satu detik pada koneksi biasa.

**Mengapa registri deklaratif.** Dengan 82 alat, pendekatan satu tampilan per alat akan menghasilkan lebih dari 80 berkas tampilan yang hampir identik dan 80 formulir yang mudah menyimpang satu sama lain. Registri menghilangkan seluruh duplikasi itu dan membuat kelengkapan dapat diperiksa secara otomatis.

**Mengapa pypdf dan pypdfium2.** pypdf menangani manipulasi struktur: menggabung, memisah, memutar, mengenkripsi, menulis metadata, dan menambahkan anotasi. pypdfium2 menangani rendering dan pembacaan posisi karakter. Keduanya berlisensi permisif, murni Python atau wheel siap pakai, dan tidak memerlukan program luar. Pembagian tugas ini penting: pypdf tidak dapat merender halaman, dan pdfium tidak dapat menulis struktur PDF baru.

**Mengapa LibreOffice untuk konversi Office.** Tidak ada pustaka Python yang mampu mengonversi DOCX, XLSX, atau PPTX ke PDF dengan ketepatan tata letak yang wajar. LibreOffice dalam mode kepala tanpa antarmuka adalah satu-satunya pilihan open source yang realistis. Konsekuensinya, alat konversi Office memerlukan program luar, dan ini dinyatakan terus terang pada antarmuka serta pada matriks kelengkapan fitur.

**Mengapa tiga mode antrean.** Mode `langsung` membuat pengujian dapat memeriksa hasil tanpa menunggu. Mode `sebaris` membuat pengembang dapat menjalankan aplikasi tanpa memasang Redis. Mode `seleri` memberi skala pada penyebaran nyata. Ketiganya memakai jalur eksekusi yang sama, sehingga tidak ada perilaku yang berbeda antar mode selain tempat berjalannya.

**Mengapa rahasia dihapus setelah pemrosesan.** Sandi dokumen hanya diperlukan selama layanan berjalan. Menyimpannya pada kolom `parameter` berarti sandi itu hidup lebih lama dari keperluannya, dan muncul pada halaman status. Registri menandai parameter rahasia melalui `PENANDA_RAHASIA`, dan mesin menghapus nilainya pada blok `finally`. Ini berlaku bahkan ketika pekerjaan gagal.

**Mengapa UUID pada pekerjaan dan berkas.** ID berurutan membocorkan jumlah dokumen yang diproses sistem dan memungkinkan penebakan. UUID menghilangkan keduanya. Ditambah pemeriksaan kepemilikan pada setiap akses, tautan hasil tidak dapat dipakai orang lain meski diketahui.

**Mengapa build Alpine CSP.** Kebijakan keamanan konten yang ketat melarang `eval` dan penyisipan skrip sebaris. Build CSP dari Alpine memaksa seluruh keadaan antarmuka dideklarasikan sebagai komponen terdaftar, yang juga membuat kode lebih mudah dibaca dan diuji.

---

## 8. Titik Perluasan

Tempat yang wajar untuk menambah kemampuan baru:

| Kebutuhan | Tempat |
| --- | --- |
| Alat PDF baru | `aplikasi/pemrosesan/layanan/` ditambah satu entri pada `aplikasi/alat_pdf/katalog.py` |
| Jenis masukan baru | `JENIS_MASUKAN` pada `aplikasi/pemrosesan/registri.py` |
| Jenis parameter baru | `JENIS_PARAMETER` pada registri, kendali pada `templat/alat/_parameter.html` |
| Mode antrean baru | `kirim_ke_antrean()` pada `aplikasi/pemrosesan/antrean.py` |
| Halaman publik baru | `aplikasi/inti/views.py` dan `konfigurasi/urls.py` |
| Tugas berkala baru | `CELERY_BEAT_SCHEDULE` pada `konfigurasi/pengaturan/basis.py` |
| Bahasa baru | `LANGUAGES` pada pengaturan, lalu `makemessages` |

Yang sebaiknya dihindari: menambah logika pemrosesan langsung di dalam tampilan, menulis formulir alat secara manual, dan memanggil `subprocess` dari tampilan. Ketiganya memutus pola yang membuat sistem ini dapat diperiksa dan diuji.

---

## 9. Batasan yang Diketahui

Dokumen ini tidak lengkap bila tidak menyebutkan apa yang belum dimiliki sistem.

- Tidak ada API publik dengan token. Semua titik akhir JSON bersifat internal untuk antarmuka dan memerlukan sesi.
- Tidak ada kolaborasi waktu nyata antar pengguna.
- Tidak ada penyimpanan objek seperti S3. Berkas disimpan pada sistem berkas lokal. Untuk penyebaran jamak, direktori `media` harus dibagi melalui volume bersama.
- Tidak ada pembatalan paksa pada pekerjaan yang sedang berjalan. Tombol batal hanya berpengaruh pada pekerjaan yang masih menunggu.
- Konversi Office bergantung sepenuhnya pada LibreOffice. Ketepatan tata letak mengikuti kemampuan LibreOffice, bukan kemampuan Dokuvia.
- Redaksi permanen merasterisasi halaman menjadi gambar. Teks pada halaman itu hilang seluruhnya, bukan hanya bagian yang ditandai. Keterbatasan ini dinyatakan pada antarmuka alat.

---

## 10. Bacaan Lanjutan

- [Struktur Proyek](STRUKTUR_PROYEK.md) untuk peta berkas lengkap
- [Dokumentasi Basis Data](DOKUMENTASI_BASIS_DATA.md) untuk skema tabel dan indeks
- [Dokumentasi API](DOKUMENTASI_API.md) untuk titik akhir JSON
- [Dokumentasi Keamanan](DOKUMENTASI_KEAMANAN.md) untuk keputusan keamanan
- [Panduan Pengembangan](PANDUAN_PENGEMBANGAN.md) untuk alur kerja sehari-hari
