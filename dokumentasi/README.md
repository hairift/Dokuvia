# Dokumentasi Dokuvia

Seluruh dokumentasi proyek Dokuvia dalam bahasa Indonesia. Setiap berkas
menjelaskan satu bagian sistem secara menyeluruh, tanpa mengulang isi berkas
lain kecuali untuk keterkaitan.

## Daftar isi

| Berkas | Isi |
| --- | --- |
| [PANDUAN_INSTALASI.md](PANDUAN_INSTALASI.md) | Pemasangan pada mesin lokal, prasyarat sistem, dan pemecahan masalah awal |
| [PANDUAN_PENGEMBANGAN.md](PANDUAN_PENGEMBANGAN.md) | Alur kerja harian pengembang, konvensi penamaan, dan penambahan alat baru |
| [ARSITEKTUR_SISTEM.md](ARSITEKTUR_SISTEM.md) | Lapisan aplikasi, aliran data pemrosesan, dan keputusan rancangan |
| [STRUKTUR_PROYEK.md](STRUKTUR_PROYEK.md) | Penjelasan setiap direktori dan berkas penting |
| [DOKUMENTASI_BASIS_DATA.md](DOKUMENTASI_BASIS_DATA.md) | Skema tabel, relasi, indeks, dan masa simpan data |
| [DOKUMENTASI_API.md](DOKUMENTASI_API.md) | Titik akhir JSON, HTMX, dan bentuk tanggapannya |
| [DOKUMENTASI_KEAMANAN.md](DOKUMENTASI_KEAMANAN.md) | Kendali keamanan, ancaman yang ditangani, dan batasannya |
| [KEBIJAKAN_PRIVASI.md](KEBIJAKAN_PRIVASI.md) | Data yang diproses, masa simpan, dan hak pengguna |
| [PANDUAN_PENGGUNA.md](PANDUAN_PENGGUNA.md) | Cara memakai setiap kategori alat langkah demi langkah |
| [PANDUAN_ADMINISTRATOR.md](PANDUAN_ADMINISTRATOR.md) | Pengelolaan panel administrasi dan perintah pemeliharaan |
| [PANDUAN_DEPLOYMENT.md](PANDUAN_DEPLOYMENT.md) | Penyebaran ke server produksi dengan Docker maupun tanpa Docker |
| [PANDUAN_PENGUJIAN.md](PANDUAN_PENGUJIAN.md) | Menjalankan pengujian, membaca hasil, dan menambah pengujian baru |
| [PANDUAN_KONTRIBUSI.md](PANDUAN_KONTRIBUSI.md) | Aturan kontribusi, gaya kode, dan alur peninjauan |
| [DAFTAR_FITUR.md](DAFTAR_FITUR.md) | Rincian seluruh 82 alat beserta parameternya |
| [CHANGELOG.md](CHANGELOG.md) | Riwayat perubahan setiap versi |
| [MATRIKS_KELENGKAPAN_FITUR.md](MATRIKS_KELENGKAPAN_FITUR.md) | Status jujur setiap fitur, termasuk yang belum lengkap |

## Cara membaca dokumentasi ini

Bila Anda baru mengenal Dokuvia, mulailah dari urutan berikut:

1. [PANDUAN_INSTALASI.md](PANDUAN_INSTALASI.md) untuk menjalankan aplikasi.
2. [PANDUAN_PENGGUNA.md](PANDUAN_PENGGUNA.md) untuk memahami cara kerja alat.
3. [ARSITEKTUR_SISTEM.md](ARSITEKTUR_SISTEM.md) untuk memahami rancangan internal.
4. [PANDUAN_PENGEMBANGAN.md](PANDUAN_PENGEMBANGAN.md) bila akan mengubah kode.

Bila Anda akan menyebarkan ke server, langsung ke
[PANDUAN_DEPLOYMENT.md](PANDUAN_DEPLOYMENT.md).

## Dokumentasi juga tersedia di dalam aplikasi

Seluruh berkas pada direktori ini ditampilkan pada halaman `/dokumentasi/`
di dalam aplikasi, sehingga pengguna tidak perlu membuka repositori untuk
membacanya. Berkas yang belum tersedia akan ditandai dengan jelas sebagai
belum tersedia, bukan ditampilkan sebagai halaman kosong.

## Konvensi penulisan

- Bahasa Indonesia baku, tanpa singkatan yang tidak lazim.
- Tidak memakai tanda pisah panjang. Gunakan koma, titik dua, atau tanda kurung.
- Nama variabel, fungsi, dan tabel ditulis dalam bentuk kode sebaris.
- Setiap perintah terminal ditulis pada blok kode tersendiri.
- Setiap angka yang disebut harus berasal dari kondisi nyata, bukan perkiraan.

## Lisensi dokumentasi

Dokumentasi ini merupakan bagian dari Dokuvia dan dirilis di bawah
GNU Affero General Public License versi 3 atau lebih baru.
Hak cipta (C) 2026 Muhammad Arif Triyana.
