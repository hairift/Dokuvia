# Dokumentasi Basis Data

Dokuvia memakai PostgreSQL sebagai basis data tunggal. Seluruh nama tabel dan kolom berbahasa Indonesia. Dokumen ini menjelaskan setiap tabel, kolomnya, dan alasan di balik pilihan tipe data.

---

## 1. Gambaran Umum

Ada tiga belas tabel aplikasi. Lima di antaranya membentuk alur utama, sisanya mendukung autentikasi, pengawasan, dan personalisasi.

```
pengguna
  ├── profil_pengguna            1 ke 1
  ├── token_atur_ulang_sandi     1 ke banyak
  ├── token_verifikasi_surel     1 ke banyak
  ├── sesi_pengguna              1 ke banyak
  ├── notifikasi                 1 ke banyak
  └── pekerjaan_pemrosesan       1 ke banyak
        ├── berkas_dokumen       1 ke banyak
        │     └── dokumen_ruang_kerja  1 ke 1
        └── riwayat_aktivitas    1 ke banyak

konfigurasi_sistem   berdiri sendiri
konfigurasi_alat     berdiri sendiri
catatan_audit        berdiri sendiri, pengguna boleh kosong
```

Selain tabel aplikasi, Django membuat tabel pendukung: `django_migrations`, `django_session`, `django_content_type`, `django_admin_log`, dan tabel izin bawaan.

---

## 2. Tabel `pengguna`

Model `akun.Pengguna`, model pengguna kustom yang menggantikan `auth.User`. Kolom `surel` dipakai sebagai pengenal masuk, bukan `username`.

| Kolom | Tipe | Null | Keterangan |
| --- | --- | --- | --- |
| `id` | bigint | tidak | Kunci utama, penomoran otomatis |
| `password` | varchar(128) | tidak | Sandi ter-hash. Nama kolom mengikuti kontrak Django dan tidak diubah |
| `last_login` | timestamptz | ya | Diisi otomatis oleh Django |
| `is_superuser` | boolean | tidak | Bawaan `false` |
| `surel` | varchar(254) | tidak | Unik. Dipakai untuk masuk |
| `nama_pengguna` | varchar(40) | tidak | Unik. Dapat dipakai untuk masuk |
| `nama_lengkap` | varchar(150) | tidak | Bawaan kosong |
| `is_active` | boolean | tidak | Bawaan `true` |
| `is_staff` | boolean | tidak | Bawaan `false` |
| `surel_terverifikasi` | boolean | tidak | Bawaan `false`. Diisi setelah tautan verifikasi dibuka |
| `bahasa` | varchar(5) | tidak | Bawaan `id`. Pilihan: `id`, `en` |
| `tema` | varchar(10) | tidak | Bawaan `sistem`. Pilihan: `terang`, `gelap`, `sistem` |
| `setuju_syarat` | boolean | tidak | Bawaan `false`. Wajib benar saat pendaftaran |
| `tanggal_gabung` | timestamptz | tidak | Diisi otomatis saat dibuat |
| `terakhir_masuk` | timestamptz | ya | Diperbarui setiap kali masuk berhasil |

Catatan: `surel` dan `nama_pengguna` keduanya unik dan keduanya diterima oleh `BackendSurelAtauNamaPengguna`. Perbandingan surel tidak membedakan huruf besar dan kecil, karena formulir menormalkan masukan sebelum menyimpan.

---

## 3. Tabel `profil_pengguna`

Model `akun.ProfilPengguna`, terhubung satu ke satu dengan `pengguna`.

| Kolom | Tipe | Null | Keterangan |
| --- | --- | --- | --- |
| `pengguna_id` | bigint | tidak | Kunci utama sekaligus kunci asing ke `pengguna` |
| `dibuat_pada` | timestamptz | tidak | Otomatis |
| `diperbarui_pada` | timestamptz | tidak | Otomatis |
| `nama_tampilan` | varchar(150) | tidak | Nama yang ditampilkan pada antarmuka |
| `institusi` | varchar(150) | tidak | |
| `jabatan` | varchar(120) | tidak | |
| `nomor_telepon` | varchar(30) | tidak | |
| `situs_web` | varchar(255) | tidak | |
| `avatar` | varchar(100) | ya | Jalur relatif terhadap `MEDIA_ROOT` |
| `zona_waktu` | varchar(64) | tidak | Bawaan `Asia/Jakarta` |
| `notifikasi_surel` | boolean | tidak | Bawaan `true` |
| `simpan_riwayat` | boolean | tidak | Bawaan `true`. Bila `false`, riwayat tidak dicatat |
| `masa_simpan_hasil_jam` | integer | tidak | Bawaan `168` (tujuh hari) |

Kolom `masa_simpan_hasil_jam` menentukan berapa lama hasil pemrosesan disimpan sebelum dibersihkan. Nilai ini dibatasi oleh `MASA_SIMPAN_HASIL_TERDAFTAR_MENIT` pada pengaturan agar tidak melebihi kebijakan sistem.

---

## 4. Tabel `token_atur_ulang_sandi`

| Kolom | Tipe | Null | Keterangan |
| --- | --- | --- | --- |
| `id` | bigint | tidak | Kunci utama |
| `pengguna_id` | bigint | tidak | Kunci asing ke `pengguna`, dihapus berantai |
| `sidik_token` | varchar(64) | tidak | Unik. SHA-256 dari token mentah |
| `dibuat_pada` | timestamptz | tidak | Otomatis |
| `kedaluwarsa_pada` | timestamptz | tidak | Bawaan satu jam sejak dibuat |
| `digunakan_pada` | timestamptz | ya | Diisi saat token dipakai. Token dengan nilai ini tidak berlaku lagi |
| `alamat_ip` | inet | ya | Alamat IP peminta |

Token mentah tidak pernah disimpan. Yang disimpan hanya sidik SHA-256, sehingga bila basis data bocor, tautan atur ulang sandi tidak dapat direkonstruksi. Kolom `digunakan_pada` membuat setiap token hanya dapat dipakai sekali.

---

## 5. Tabel `token_verifikasi_surel`

| Kolom | Tipe | Null | Keterangan |
| --- | --- | --- | --- |
| `id` | bigint | tidak | Kunci utama |
| `pengguna_id` | bigint | tidak | Kunci asing ke `pengguna` |
| `sidik_token` | varchar(64) | tidak | Unik. SHA-256 dari token mentah |
| `dibuat_pada` | timestamptz | tidak | Otomatis |
| `kedaluwarsa_pada` | timestamptz | tidak | Bawaan tiga hari |
| `digunakan_pada` | timestamptz | ya | Sekali pakai |

---

## 6. Tabel `sesi_pengguna`

Mencatat sesi aktif agar pengguna dapat melihat perangkat yang sedang masuk dan mencabutnya.

| Kolom | Tipe | Null | Keterangan |
| --- | --- | --- | --- |
| `id` | bigint | tidak | Kunci utama |
| `pengguna_id` | bigint | tidak | Kunci asing ke `pengguna` |
| `kunci_sesi` | varchar(64) | tidak | Unik. Kunci sesi Django |
| `alamat_ip` | inet | ya | |
| `agen_pengguna` | varchar(300) | tidak | String agen pengguna lengkap |
| `perangkat` | varchar(80) | tidak | Nama perangkat yang sudah diringkas, misalnya "Chrome di Windows" |
| `dibuat_pada` | timestamptz | tidak | Otomatis |
| `terakhir_aktif` | timestamptz | tidak | Diperbarui saat sesi dipakai |
| `dicabut_pada` | timestamptz | ya | Diisi saat pengguna mencabut sesi dari halaman keamanan |

Pencabutan sesi bekerja dengan menghapus baris pada `django_session` yang cocok, lalu menandai baris di sini. Kolom `dicabut_pada` disimpan untuk keperluan audit, bukan untuk pemeriksaan otorisasi.

---

## 7. Tabel `pekerjaan_pemrosesan`

Tabel inti. Satu baris mewakili satu kali penggunaan alat.

| Kolom | Tipe | Null | Keterangan |
| --- | --- | --- | --- |
| `id` | uuid | tidak | Kunci utama. Tidak berurutan sehingga tidak dapat ditebak |
| `pengguna_id` | bigint | ya | Kunci asing ke `pengguna`. Kosong untuk tamu |
| `kunci_tamu` | varchar(64) | tidak | Kunci sesi tamu. Kosong untuk pengguna terdaftar |
| `kode_alat` | varchar(60) | tidak | Kode alat dari registri, misalnya `gabung-pdf` |
| `nama_alat` | varchar(120) | tidak | Nama alat saat pekerjaan dibuat, disalin agar riwayat tetap terbaca meski nama alat berubah |
| `kategori_alat` | varchar(30) | tidak | Kategori saat pekerjaan dibuat |
| `status` | varchar(20) | tidak | Bawaan `menunggu` |
| `kemajuan` | smallint | tidak | Bawaan `0`. Rentang 0 sampai 100 |
| `pesan_status` | varchar(200) | tidak | Pesan tahap terakhir, misalnya "Menyiapkan dokumen" |
| `galat` | text | tidak | Pesan galat yang dapat dibaca pengguna |
| `parameter` | jsonb | tidak | Bawaan objek kosong. Nilai rahasia dihapus setelah pemrosesan |
| `token_unduh` | varchar(64) | tidak | Unik. Dibuat otomatis saat pekerjaan dibuat |
| `nama_keluaran` | varchar(200) | tidak | Nama berkas hasil utama |
| `jumlah_halaman_masukan` | integer | tidak | Bawaan `0` |
| `jumlah_halaman_keluaran` | integer | tidak | Bawaan `0` |
| `ukuran_masukan` | bigint | tidak | Bawaan `0`. Satuan byte |
| `ukuran_keluaran` | bigint | tidak | Bawaan `0`. Satuan byte |
| `alamat_ip` | inet | ya | Alamat IP peminta |
| `dibuat_pada` | timestamptz | tidak | Otomatis |
| `dimulai_pada` | timestamptz | ya | Diisi saat mesin mulai bekerja |
| `selesai_pada` | timestamptz | ya | Diisi saat pekerjaan berakhir, baik selesai maupun gagal |
| `kedaluwarsa_pada` | timestamptz | tidak | Batas waktu penyimpanan hasil |

Nilai yang sah untuk `status`: `menunggu`, `antrean`, `diproses`, `selesai`, `gagal`, `kedaluwarsa`, `dibatalkan`.

Indeks:

| Nama indeks | Kolom | Dipakai untuk |
| --- | --- | --- |
| `idx_kerja_pengguna` | `pengguna_id`, `-dibuat_pada` | Daftar riwayat milik pengguna, terbaru lebih dulu |
| `idx_kerja_tamu` | `kunci_tamu`, `-dibuat_pada` | Daftar riwayat tamu |
| `idx_kerja_status_exp` | `status`, `kedaluwarsa_pada` | Pencarian pekerjaan yang siap dibersihkan |

Kolom `nama_alat` dan `kategori_alat` sengaja diduplikasi dari registri. Alasannya: registri adalah kode, dan kode berubah. Riwayat harus tetap menampilkan nama alat seperti saat pekerjaan dibuat, bukan nama barunya.

---

## 8. Tabel `berkas_dokumen`

Mencatat setiap berkas fisik yang terkait sebuah pekerjaan, baik masukan maupun keluaran.

| Kolom | Tipe | Null | Keterangan |
| --- | --- | --- | --- |
| `id` | uuid | tidak | Kunci utama |
| `pekerjaan_id` | uuid | tidak | Kunci asing ke `pekerjaan_pemrosesan`, dihapus berantai |
| `peran` | varchar(10) | tidak | Bawaan `masukan`. Pilihan: `masukan`, `keluaran` |
| `nama_asli` | varchar(255) | tidak | Nama berkas seperti yang diunggah atau dihasilkan |
| `nama_simpanan` | varchar(120) | tidak | Unik. Nama pada disk, diberi awalan acak |
| `jalur_relatif` | varchar(400) | tidak | Jalur terhadap `MEDIA_ROOT`, memakai garis miring |
| `ukuran_byte` | bigint | tidak | Bawaan `0` |
| `tipe_mime` | varchar(120) | tidak | |
| `hash_sha256` | varchar(64) | tidak | Sidik isi berkas |
| `jumlah_halaman` | integer | tidak | Bawaan `0`. Hanya bermakna untuk PDF |
| `urutan` | smallint | tidak | Bawaan `0`. Urutan tampil dan urutan gabung |
| `dibuat_pada` | timestamptz | tidak | Otomatis |

Indeks `idx_berkas_kerja_peran` pada `pekerjaan_id` dan `peran` mempercepat pemisahan berkas masukan dan keluaran, yang dilakukan pada setiap pembukaan halaman status.

Kolom `nama_simpanan` diberi awalan potongan UUID. Tujuannya menghindari tabrakan bila dua pengguna mengunggah berkas dengan nama sama, dan menghindari nama berkas yang dapat ditebak dari luar.

Kolom `hash_sha256` bukan sekadar catatan. Alat `verifikasi-integritas` menghitung ulang sidik ini dan membandingkannya, sehingga pengguna dapat memastikan berkas yang diunduh tidak berubah.

---

## 9. Tabel `dokumen_ruang_kerja`

Menyimpan berkas hasil yang dipilih pengguna untuk disimpan permanen.

| Kolom | Tipe | Null | Keterangan |
| --- | --- | --- | --- |
| `id` | uuid | tidak | Kunci utama |
| `dibuat_pada` | timestamptz | tidak | Otomatis |
| `diperbarui_pada` | timestamptz | tidak | Otomatis |
| `pengguna_id` | bigint | tidak | Kunci asing ke `pengguna` |
| `berkas_id` | uuid | tidak | Unik. Kunci asing ke `berkas_dokumen` |
| `nama_tampilan` | varchar(200) | tidak | Nama yang dilihat pengguna |
| `catatan` | text | tidak | Catatan bebas |
| `favorit` | boolean | tidak | Bawaan `false` |
| `label` | varchar(80) | tidak | Label tunggal untuk penyaringan |
| `terakhir_dibuka` | timestamptz | ya | |

Indeks `idx_ruang_pengguna` pada `pengguna_id` dan `-diperbarui_pada` mendukung urutan tampilan ruang kerja.

Kunci asing `berkas_id` bersifat unik. Artinya satu berkas hanya dapat disimpan sekali. Ini mencegah penggandaan entri ketika pengguna menekan tombol simpan dua kali.

---

## 10. Tabel `riwayat_aktivitas`

Catatan peristiwa yang ditampilkan pada halaman riwayat. Berbeda dari `catatan_audit` yang berorientasi keamanan, tabel ini berorientasi ke pengalaman pengguna.

| Kolom | Tipe | Null | Keterangan |
| --- | --- | --- | --- |
| `id` | bigint | tidak | Kunci utama |
| `pengguna_id` | bigint | ya | Kosong untuk tamu |
| `kunci_tamu` | varchar(64) | tidak | |
| `jenis` | varchar(20) | tidak | Pilihan: `unggah`, `pemrosesan`, `unduh`, `hapus`, `masuk`, `keluar`, `pengaturan`, `keamanan` |
| `kode_alat` | varchar(60) | tidak | |
| `nama_alat` | varchar(120) | tidak | |
| `keterangan` | varchar(255) | tidak | |
| `pekerjaan_id` | uuid | ya | Kunci asing ke `pekerjaan_pemrosesan` |
| `alamat_ip` | inet | ya | |
| `dibuat_pada` | timestamptz | tidak | Otomatis |

Indeks: `idx_riwayat_pengguna` pada `pengguna_id` dan `-dibuat_pada`, serta `idx_riwayat_tamu` pada `kunci_tamu` dan `-dibuat_pada`.

Riwayat tidak dicatat bila pengguna mematikan `simpan_riwayat` pada profilnya. Pemeriksaan dilakukan di lapisan tampilan sebelum baris dibuat, bukan dengan menghapus setelahnya.

---

## 11. Tabel `catatan_audit`

Jejak peristiwa yang berkaitan dengan keamanan. Tidak ditampilkan ke pengguna biasa.

| Kolom | Tipe | Null | Keterangan |
| --- | --- | --- | --- |
| `id` | bigint | tidak | Kunci utama |
| `waktu` | timestamptz | tidak | Otomatis |
| `pengguna_id` | bigint | ya | Boleh kosong, misalnya untuk percobaan masuk yang gagal |
| `jenis_aksi` | varchar(30) | tidak | Pilihan: `masuk`, `masuk_gagal`, `keluar`, `daftar`, `atur_ulang_sandi`, `ubah_sandi`, `unggah`, `pemrosesan`, `unduh`, `hapus_akun`, `admin`, `keamanan` |
| `objek` | varchar(200) | tidak | Pengenal objek terkait, misalnya `pekerjaan:<uuid>` |
| `keterangan` | text | tidak | |
| `alamat_ip` | inet | ya | |
| `agen_pengguna` | varchar(300) | tidak | |
| `data` | jsonb | tidak | Bawaan objek kosong. Data tambahan terstruktur |

Indeks `idx_audit_aksi_waktu` pada `jenis_aksi` dan `-waktu` mendukung pencarian cepat untuk jenis aksi tertentu dalam rentang waktu.

Catatan audit tidak pernah menyimpan sandi, token mentah, atau isi dokumen. Ketika pemrosesan gagal karena kesalahan tak terduga, yang disimpan hanyalah nama jenis galat dan potongan pesan maksimal 500 karakter.

---

## 12. Tabel `konfigurasi_sistem`

Menyimpan pengaturan yang dapat diubah tanpa menyentuh kode.

| Kolom | Tipe | Null | Keterangan |
| --- | --- | --- | --- |
| `id` | bigint | tidak | Kunci utama |
| `dibuat_pada` | timestamptz | tidak | Otomatis |
| `diperbarui_pada` | timestamptz | tidak | Otomatis |
| `kunci` | varchar(120) | tidak | Unik |
| `nilai` | text | tidak | Nilai selalu disimpan sebagai teks |
| `tipe` | varchar(20) | tidak | Bawaan `teks`. Pilihan: `teks`, `angka`, `boolean`, `json` |
| `kategori` | varchar(20) | tidak | Bawaan `umum`. Pilihan: `umum`, `unggahan`, `penyimpanan`, `pemrosesan`, `keamanan`, `surel` |
| `keterangan` | varchar(255) | tidak | Penjelasan untuk administrator |

Kolom `nilai` bertipe teks dan `tipe` menentukan cara membacanya. Pola ini dipilih agar satu tabel dapat menampung nilai dari berbagai jenis tanpa kolom yang sebagian besar kosong.

Konfigurasi pada tabel ini melengkapi, bukan menggantikan, pengaturan pada `konfigurasi/pengaturan/`. Nilai yang menyangkut keamanan proses tetap hanya dapat diubah melalui variabel lingkungan.

---

## 13. Tabel `konfigurasi_alat`

Memungkinkan administrator menonaktifkan alat atau menyesuaikan batasnya tanpa mengubah kode dan tanpa deployment ulang.

| Kolom | Tipe | Null | Keterangan |
| --- | --- | --- | --- |
| `id` | bigint | tidak | Kunci utama |
| `dibuat_pada` | timestamptz | tidak | Otomatis |
| `diperbarui_pada` | timestamptz | tidak | Otomatis |
| `kode_alat` | varchar(60) | tidak | Unik. Menunjuk kode pada registri |
| `aktif` | boolean | tidak | Bawaan `true` |
| `batas_ukuran_berkas` | bigint | ya | Bila kosong, memakai batas global |
| `batas_jumlah_berkas` | smallint | ya | Bila kosong, memakai batas global |
| `urutan` | smallint | tidak | Bawaan `100`. Urutan tampil pada katalog |
| `catatan_internal` | text | tidak | Alasan penonaktifan, hanya terlihat administrator |

Alat yang dinonaktifkan tetap muncul di katalog dengan penanda tidak tersedia, tetapi permintaan pemrosesan ditolak. Ini lebih baik daripada menyembunyikannya, karena pengguna yang sudah menyimpan tautan akan mendapat penjelasan, bukan halaman 404.

---

## 14. Tabel `notifikasi`

| Kolom | Tipe | Null | Keterangan |
| --- | --- | --- | --- |
| `id` | bigint | tidak | Kunci utama |
| `pengguna_id` | bigint | tidak | Kunci asing ke `pengguna` |
| `judul` | varchar(150) | tidak | |
| `pesan` | text | tidak | |
| `jenis` | varchar(20) | tidak | Bawaan `info`. Pilihan: `info`, `berhasil`, `peringatan`, `galat` |
| `tautan` | varchar(300) | tidak | Alamat tujuan bila notifikasi diklik |
| `dibaca_pada` | timestamptz | ya | Kosong berarti belum dibaca |
| `dibuat_pada` | timestamptz | tidak | Otomatis |

Indeks `idx_notif_pengguna` pada `pengguna_id` dan `dibaca_pada` mendukung penghitungan notifikasi belum dibaca, yang dijalankan pada setiap pemuatan halaman melalui penyusun konteks.

---

## 15. Strategi Indeks

Indeks ditambahkan hanya pada pola kueri yang benar-benar dipakai.

| Pola kueri | Indeks |
| --- | --- |
| Riwayat pengguna, terbaru dulu | `idx_kerja_pengguna` |
| Riwayat tamu, terbaru dulu | `idx_kerja_tamu` |
| Pembersihan pekerjaan kedaluwarsa | `idx_kerja_status_exp` |
| Berkas masukan dan keluaran satu pekerjaan | `idx_berkas_kerja_peran` |
| Ruang kerja pengguna | `idx_ruang_pengguna` |
| Riwayat aktivitas pengguna | `idx_riwayat_pengguna` |
| Riwayat aktivitas tamu | `idx_riwayat_tamu` |
| Audit per jenis aksi | `idx_audit_aksi_waktu` |
| Notifikasi belum dibaca | `idx_notif_pengguna` |

Kunci asing sudah memiliki indeks bawaan dari PostgreSQL. Kolom unik seperti `surel`, `nama_pengguna`, `kode_alat`, `token_unduh`, `nama_simpanan`, dan `sidik_token` juga terindeks melalui batasan unik.

Tidak ada indeks tambahan pada `parameter` atau `data`. Pencarian di dalam JSON tidak dipakai pada alur mana pun, dan indeks GIN pada kolom JSON akan menambah biaya tulis tanpa manfaat nyata.

---

## 16. Pemeliharaan Rutin

**Pembersihan pekerjaan kedaluwarsa.** Jalankan setiap jam melalui cron atau Celery:

```bash
python manage.py bersihkan_pekerjaan --hari 7
```

Perintah ini menghapus baris dan berkas fisiknya dalam bongkahan 200 baris agar tidak mengunci tabel terlalu lama. Tambahkan `--dry-run` untuk melihat apa yang akan dihapus tanpa menghapus.

**Pekerjaan macet.** Pekerjaan berstatus `diproses` lebih dari 30 menit ditandai gagal oleh `tandai_pekerjaan_macet()`. Tugas Celery menjalankannya setiap sepuluh menit. Tanpa Redis, jalankan secara manual atau melalui cron.

**Pemeliharaan tabel.** PostgreSQL menjalankan autovacuum secara bawaan. Untuk tabel `catatan_audit` yang tumbuh terus, pertimbangkan kebijakan penyimpanan: hapus baris lebih tua dari satu tahun, atau pindahkan ke tabel arsip.

**Cadangan.** Gunakan `pg_dump` untuk basis data dan salin direktori `media/` secara terpisah. Keduanya harus dicadangkan pada waktu yang berdekatan, karena baris `berkas_dokumen` menunjuk berkas fisik. Memulihkan basis data tanpa media akan menghasilkan catatan tanpa berkas.

Contoh:

```bash
pg_dump -Fc -U dokuvia dokuvia > cadangan-dokuvia-$(date +%F).dump
tar -czf media-dokuvia-$(date +%F).tar.gz media/
```

---

## 17. Membuat Basis Data dari Awal

```sql
CREATE DATABASE dokuvia WITH ENCODING 'UTF8' TEMPLATE template0;
CREATE USER dokuvia WITH PASSWORD 'ganti-sandi-ini';
ALTER ROLE dokuvia SET client_encoding TO 'utf8';
ALTER ROLE dokuvia SET default_transaction_isolation TO 'read committed';
ALTER ROLE dokuvia SET timezone TO 'Asia/Jakarta';
GRANT ALL PRIVILEGES ON DATABASE dokuvia TO dokuvia;
ALTER USER dokuvia CREATEDB;
```

`ALTER USER dokuvia CREATEDB` diperlukan agar pengujian otomatis dapat membuat basis data uji sementara.

Setelah itu:

```bash
python manage.py migrate
```

---

## 18. Bacaan Lanjutan

- [Arsitektur Sistem](ARSITEKTUR_SISTEM.md) untuk aliran data yang mengisi tabel ini
- [Dokumentasi Keamanan](DOKUMENTASI_KEAMANAN.md) untuk perlakuan data sensitif
- [Panduan Administrator](PANDUAN_ADMINISTRATOR.md) untuk tugas pemeliharaan
