# Dokumentasi Keamanan

Dokumen ini menjelaskan keputusan keamanan pada Dokuvia, mekanisme yang diterapkan, dan batasan yang masih ada. Tujuannya bukan menakut-nakuti, tetapi memberi gambaran jujur agar administrator dan pengembang tahu apa yang sudah dijaga dan apa yang masih menjadi tanggung jawab mereka.

---

## 1. Model Ancaman

Dokuvia menerima berkas dari pengguna yang tidak dikenal, memprosesnya dengan pustaka yang mengurai format kompleks, dan mengembalikan hasilnya. Aset yang dilindungi:

| Aset | Risiko bila bocor atau rusak |
| --- | --- |
| Isi dokumen pengguna | Kebocoran data pribadi, rahasia dagang, atau dokumen resmi |
| Sandi dokumen yang diunggah | Akses ke dokumen lain yang dilindungi sandi sama |
| Sandi akun pengguna | Pengambilalihan akun |
| Token atur ulang sandi | Pengambilalihan akun tanpa mengetahui sandi |
| Berkas hasil pemrosesan | Kebocoran hasil kerja pengguna lain |
| Integritas server | Eksekusi kode melalui berkas berbahaya |

Ancaman yang diperhitungkan:

1. Unggahan berkas berbahaya yang menyamar sebagai format lain.
2. Upaya membaca berkas milik pengguna lain dengan menebak atau menukar pengenal.
3. Pengambilalihan akun melalui tebakan sandi, pengisian kredensial otomatis, atau tautan atur ulang yang dicuri.
4. Eksekusi kode melalui injeksi pada nama berkas, parameter, atau isi dokumen.
5. Pemakaian sumber daya berlebihan untuk membuat layanan tidak tersedia.
6. Kebocoran data melalui log, pesan galat, atau halaman status.

---

## 2. Autentikasi

### 2.1 Model pengguna

Pengguna kustom `akun.Pengguna` memakai `surel` sebagai pengenal masuk. Kolom `nama_pengguna` juga unik dan dapat dipakai untuk masuk melalui `BackendSurelAtauNamaPengguna`.

Hanya autentikasi surel dan sandi yang tersedia. Tidak ada masuk melalui penyedia identitas pihak ketiga. Ini keputusan sadar: setiap jalur masuk tambahan adalah permukaan serangan tambahan dan ketergantungan pada pihak luar.

### 2.2 Hashing sandi

Hasher utama adalah Argon2id melalui `argon2-cffi`, diikuti PBKDF2-SHA256, PBKDF2-SHA1, dan scrypt sebagai cadangan untuk hash lama.

Argon2id dipilih karena tahan terhadap serangan berbasis GPU dan memory-hard, sehingga biaya menebak sandi secara massal jauh lebih tinggi dibanding PBKDF2. Parameter bawaannya mengikuti rekomendasi pustaka, bukan nilai yang diturunkan untuk menghemat memori.

### 2.3 Validator sandi

Lima validator berjalan pada setiap penetapan sandi:

| Validator | Ketentuan |
| --- | --- |
| `UserAttributeSimilarityValidator` | Sandi tidak boleh mirip dengan nama lengkap, surel, atau nama pengguna |
| `MinimumLengthValidator` | Minimal 10 karakter |
| `CommonPasswordValidator` | Ditolak bila ada pada daftar 20.000 sandi paling umum |
| `NumericPasswordValidator` | Ditolak bila seluruhnya angka |
| `ValidatorKekuatanSandi` | Validator khusus proyek: menolak kata yang berkaitan dengan nama aplikasi dan pola berulang |

Batas 10 karakter lebih tinggi dari bawaan Django (8). Alasannya, aplikasi ini menyimpan dokumen pribadi, sehingga biaya kenyamanan pengguna sepadan dengan pengurangan risiko.

### 2.4 Sesi

| Pengaturan | Nilai | Alasan |
| --- | --- | --- |
| `SESSION_COOKIE_AGE` | 14 hari | Keseimbangan antara kenyamanan dan risiko sesi terbengkalai |
| `SESSION_EXPIRE_AT_BROWSER_CLOSE` | `False` | Pengguna dapat menutup peramban tanpa kehilangan pekerjaan yang sedang berjalan |
| `SESSION_COOKIE_HTTPONLY` | `True` | Mencegah JavaScript membaca kuki sesi |
| `SESSION_COOKIE_SAMESITE` | `Lax` | Mencegah pengiriman kuki pada permintaan lintas situs |
| `SESSION_COOKIE_SECURE` | `True` pada produksi | Kuki hanya dikirim melalui HTTPS |
| `SESSION_ENGINE` | Basis data | Sesi dapat dicabut dari sisi server |

Pencabutan sesi benar-benar menghapus baris pada tabel sesi, bukan hanya menandainya. Sesi yang dicabut tidak dapat dipakai lagi meski kukinya masih dipegang peramban.

### 2.5 Verifikasi surel

Alamat surel diverifikasi melalui token sekali pakai. Kolom `surel_terverifikasi` pada tabel pengguna menandai statusnya. Verifikasi tidak diwajibkan untuk memakai aplikasi, tetapi diperlukan agar pengguna dapat menerima tautan atur ulang sandi.

### 2.6 Lupa sandi

Alur lupa sandi menerbitkan token berumur satu jam. Yang disimpan pada basis data hanya sidik SHA-256 dari token. Token mentah hanya ada pada tautan yang dikirim ke pengguna. Kolom `digunakan_pada` membuat token tidak dapat dipakai dua kali.

Halaman lupa sandi selalu memberi balasan yang sama, baik alamat surel terdaftar maupun tidak. Ini mencegah penyerang memakai halaman tersebut untuk memeriksa alamat mana yang punya akun.

### 2.7 Surel yang jujur

Modul `aplikasi/akun/surel.py` menentukan mode pengiriman sebelum mengirim apa pun.

| Mode | Kondisi | Perilaku |
| --- | --- | --- |
| `konsol` | Backend konsol, locmem, atau berkas | Tautan dicetak ke konsol server dan ditampilkan pada halaman agar dapat diuji |
| `smtp` | Backend SMTP dan `DJANGO_EMAIL_HOST` terisi | Surel benar-benar dikirim |
| `tidak_terkonfigurasi` | Backend SMTP tanpa host, atau backend tidak dikenal | Tidak ada yang dikirim, dan halaman menyatakan terus terang bahwa server surel belum dikonfigurasi |

Sistem tidak pernah menampilkan pesan "surel sudah dikirim" ketika SMTP belum dikonfigurasi. Bila pengiriman gagal karena alasan lain, pengguna juga mendapat pesan bahwa pengiriman gagal, bukan pesan berhasil.

---

## 3. Otorisasi

### 3.1 Kepemilikan pekerjaan

Setiap akses ke pekerjaan melewati `boleh_diakses_oleh(pengguna, kunci_tamu)`. Aturannya:

- Bila pekerjaan memiliki `pengguna`, hanya pengguna tersebut yang berhak.
- Bila pekerjaan tidak memiliki `pengguna`, hanya sesi dengan `kunci_tamu` yang sama yang berhak.
- Selain itu, ditolak.

Kunci tamu dibuat oleh `PenjagaSesiTamu` menggunakan `secrets.token_urlsafe(32)` pada kunjungan pertama, lalu disimpan pada sesi. Kunci ini tidak pernah dikirim ke klien selain sebagai bagian dari kuki sesi.

### 3.2 Penolakan dengan 404

Ketika objek ada tetapi bukan milik peminta, sistem mengembalikan 404, bukan 403. Alasannya, 403 mengonfirmasi keberadaan objek. Dengan 404, penyerang tidak dapat membedakan "tidak ada" dari "ada tetapi bukan milik Anda".

### 3.3 Unduhan dengan token

Tautan unduhan menyertakan `?token=` yang cocok dengan `token_unduh` pekerjaan. Ini memungkinkan pengguna mengunduh hasil meski sesinya sudah berakhir, selama masa simpan belum lewat. Token ini hanya membuka unduhan, tidak membuka halaman status atau data lain.

Token dibuat dengan `secrets.token_urlsafe`, bukan dari ID pekerjaan, sehingga tidak dapat dihitung dari informasi lain.

### 3.4 Panel admin

Panel admin Django hanya dapat diakses oleh pengguna dengan `is_staff` bernilai benar. Panel ini tidak diekspos pada navigasi publik.

---

## 4. Validasi Berkas

Setiap berkas yang masuk diperlakukan sebagai tidak tepercaya.

### 4.1 Urutan pemeriksaan

`validasi_berkas()` menjalankan pemeriksaan berikut secara berurutan:

1. Nama berkas tidak kosong.
2. Ekstensi ada dan termasuk daftar yang diizinkan untuk alat tersebut.
3. Ukuran tidak nol.
4. Ukuran tidak melebihi batas jenis berkas dan batas global.
5. Tanda tangan biner pada 16 byte pertama cocok dengan yang diharapkan untuk ekstensi tersebut.

Pemeriksaan nomor lima yang paling penting. Tanpa itu, berkas apa pun dapat diberi nama `dokumen.pdf` dan lolos. Dengan itu, berkas yang mengaku PDF tetapi isinya ZIP atau teks biasa ditolak.

### 4.2 Tanda tangan yang dikenali

| Tipe | Tanda tangan |
| --- | --- |
| PDF | `%PDF-` |
| PNG | `\x89PNG\r\n\x1a\n` |
| JPEG | `\xff\xd8\xff` |
| GIF | `GIF87a` atau `GIF89a` |
| BMP | `BM` |
| TIFF | `II*\x00` atau `MM\x00*` |
| ZIP dan turunannya | `PK\x03\x04`, `PK\x05\x06`, `PK\x07\x08` |
| OLE (Office lama) | `\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1` |
| RTF | `{\rtf` |
| DER (sertifikat) | `\x30\x82`, `\x30\x83`, `\x30\x81` |
| WebP | `RIFF` diikuti `WEBP` pada byte 8 sampai 11 |

Format DOCX, XLSX, PPTX, ODT, ODS, dan ODP semuanya adalah arsip ZIP, sehingga tanda tangannya sama. Pemeriksaan lebih lanjut terhadap struktur internal arsip tidak dilakukan pada tahap unggahan; berkas diperiksa kembali oleh pustaka pembaca masing-masing saat diproses.

### 4.3 Batas ukuran

| Batas | Nilai bawaan | Variabel lingkungan |
| --- | --- | --- |
| Ukuran satu berkas | 50 MB | `DOKUVIA_BATAS_UKURAN_BERKAS` |
| Jumlah berkas per pekerjaan | 30 | `DOKUVIA_BATAS_JUMLAH_BERKAS` |
| Total unggahan per permintaan | 200 MB | `DOKUVIA_BATAS_TOTAL_UNGGAHAN` |
| Jumlah halaman PDF | 2000 | `DOKUVIA_BATAS_JUMLAH_HALAMAN` |
| Batas badan permintaan Django | 8 MB di memori | Tetap |
| Batas unggahan Nginx | 220 MB | Pada `nginx-dokuvia.conf` |

Nilai Nginx sengaja lebih tinggi dari batas aplikasi agar pengguna menerima pesan galat yang jelas dari aplikasi, bukan halaman 413 dari Nginx.

### 4.4 Nama berkas

Nama asli tidak pernah dipakai sebagai jalur penyimpanan. Berkas disimpan dengan nama `uuid4().hex` ditambah ekstensi yang sudah divalidasi, di bawah direktori `masukan/<tahun>/<bulan>/`. Nama asli hanya disimpan pada kolom `nama_asli` dan dipakai pada header `Content-Disposition` saat unduhan.

Pendekatan ini menutup seluruh kelas serangan path traversal, karakter khusus, dan tabrakan nama. Fungsi `nama_berkas_aman()` tetap dipakai untuk membersihkan nama asli sebelum ditampilkan atau dipakai pada header.

---

## 5. Keamanan Pemrosesan

### 5.1 Tidak ada eksekusi shell

Seluruh pemanggilan program luar memakai daftar argumen, bukan string yang dirakit lalu dijalankan melalui shell. Tidak ada pemakaian `shell=True` di seluruh basis kode.

### 5.2 Direktori kerja terisolasi

Setiap pekerjaan mendapat direktori sementara dari `tempfile.mkdtemp()` dengan awalan berisi ID pekerjaan. Direktori ini dihapus pada blok `finally`, termasuk ketika pekerjaan gagal atau terjadi pengecualian tak terduga.

Layanan tidak pernah menulis ke luar direktori kerjanya. Semua jalur keluaran dibangun dari `direktori_keluaran` yang diberikan konteks.

### 5.3 Sandi dokumen tidak disimpan

Ini perbaikan keamanan yang ditemukan oleh pengujian otomatis.

Parameter yang namanya mengandung penanda rahasia, yaitu mengandung kata `sandi`, dianggap rahasia. Setelah pekerjaan selesai, `_bersihkan_parameter_rahasia()` menghapus nilai tersebut dari kolom `parameter` pada basis data. Halaman status juga memakai `parameter_tampil` yang sudah membersihkan nilai rahasia sebelum dirender.

Sebelum perbaikan ini, sandi dokumen tersimpan dalam bentuk teks biasa dan tampil pada halaman status. Sesudahnya, sandi hanya hidup di memori selama pemrosesan berlangsung.

### 5.4 Verifikasi keluaran

Mesin tidak menerima klaim layanan bahwa pemrosesan berhasil. Setelah layanan selesai, mesin memeriksa bahwa ada berkas keluaran. Untuk berkas PDF, jumlah halaman dibaca ulang dari berkas hasil, bukan diambil dari klaim layanan. Berkas yang tidak dapat dibuka dianggap gagal.

### 5.5 Batas waktu

`BATAS_WAKTU_PEMROSESAN` membatasi durasi satu pekerjaan, bawaannya 300 detik. Pada mode Celery, `CELERY_TASK_TIME_LIMIT` disetel 60 detik lebih tinggi agar penghentian keras terjadi setelah penghentian lunak. `tandai_pekerjaan_macet()` menandai pekerjaan yang berjalan lebih dari 30 menit sebagai gagal.

---

## 6. Keamanan Web

### 6.1 CSRF

Seluruh permintaan yang mengubah keadaan memakai metode POST dengan token CSRF. `CSRF_COOKIE_SAMESITE` disetel `Lax` dan `CSRF_COOKIE_SECURE` aktif pada produksi.

`CSRF_TRUSTED_ORIGINS` diisi melalui variabel lingkungan `DJANGO_CSRF_TRUSTED_ORIGINS`. Pada produksi, nilai ini wajib berisi asal yang sebenarnya, bukan dibiarkan kosong.

### 6.2 Kebijakan keamanan konten

```
default-src 'self';
script-src 'self' 'unsafe-inline';
style-src 'self' 'unsafe-inline';
img-src 'self' data: blob:;
font-src 'self' data:;
connect-src 'self';
frame-ancestors 'self';
object-src 'none';
base-uri 'self';
form-action 'self'
```

`unsafe-inline` pada `script-src` dan `style-src` masih diperlukan karena Alpine.js dan Tailwind menyisipkan atribut sebaris. Ini kompromi yang diketahui. Untuk memperketatnya, gaya sebaris dapat dipindahkan ke kelas dan Alpine dapat memakai build CSP penuh dengan komponen terdaftar.

Yang sudah ditegakkan dengan ketat: tidak ada skrip dari domain luar, tidak ada plugin, tidak ada `eval` dari sumber luar, dan halaman tidak dapat dibingkai oleh situs lain.

### 6.3 Header keamanan

| Header | Nilai | Fungsi |
| --- | --- | --- |
| `Content-Security-Policy` | Lihat di atas | Membatasi sumber daya yang boleh dimuat |
| `X-Content-Type-Options` | `nosniff` | Mencegah peramban menebak tipe berkas |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | Membatasi informasi yang dikirim ke situs lain |
| `Permissions-Policy` | `camera=(self), microphone=(), geolocation=()` | Menonaktifkan kamera, mikrofon, dan lokasi kecuali yang diperlukan |
| `X-Frame-Options` | `SAMEORIGIN` | Mencegah pembingkaian oleh situs lain |
| `Cross-Origin-Opener-Policy` | `same-origin` | Memisahkan konteks penjelajahan |

Pada produksi, `SECURE_HSTS_SECONDS` disetel satu tahun dengan `includeSubDomains` dan `preload`. `SECURE_SSL_REDIRECT` mengalihkan seluruh permintaan HTTP ke HTTPS.

### 6.4 Pembatasan laju

Pembatasan dilakukan per alamat IP dengan jendela waktu tetap, memakai cache sebagai penyimpanan penghitung. Bila cache gagal, pembatasan dilewati alih-alih memblokir seluruh lalu lintas. Ini keputusan sadar: ketersediaan layanan lebih diprioritaskan daripada pembatasan sempurna ketika cache bermasalah.

Keterbatasan yang perlu diketahui: pembatasan per IP dapat dilewati melalui banyak alamat IP, dan pengguna di balik satu NAT berbagi kuota. Untuk penyebaran besar, pembatasan perlu ditambah per akun.

### 6.5 Pencegahan injeksi

Seluruh keluaran pada templat melewati pelolosan otomatis Django. Tidak ada pemakaian `|safe` pada data yang berasal dari pengguna. Konten dokumentasi Markdown diubah menjadi HTML, tetapi berkasnya berasal dari repositori, bukan dari unggahan pengguna.

Kueri basis data memakai ORM. Tidak ada SQL yang dirakit dari masukan pengguna. Satu-satunya pemakaian `.extra()` ada pada statistik dasbor, dan bagian yang disisipkan adalah ekspresi tetap, bukan masukan pengguna.

---

## 7. Penanganan Galat dan Log

### 7.1 Pesan galat untuk pengguna

Pengguna menerima pesan berbahasa Indonesia yang menjelaskan apa yang salah dan apa yang dapat dilakukan. Galat tak terduga tidak menampilkan jejak tumpukan, nama kelas, atau jalur berkas. Pesan yang ditampilkan adalah kalimat tetap yang menyuruh mencoba lagi dan menghubungi administrator.

### 7.2 Jejak internal

Ketika terjadi galat tak terduga, nama jenis galat dan potongan pesan maksimal 500 karakter disimpan pada `CatatanAudit` dengan jenis aksi `keamanan`. Ini memungkinkan penelusuran tanpa membocorkan detail ke pengguna.

### 7.3 Yang tidak dicatat

Sistem tidak mencatat:

- sandi akun dalam bentuk apa pun
- sandi dokumen
- token atur ulang sandi atau token verifikasi
- isi dokumen pengguna
- nama berkas lengkap pada tingkat log informasi

Yang dicatat: ID pekerjaan, kode alat, jenis galat, dan waktu. ID pekerjaan cukup untuk menelusuri masalah tanpa membuka isi dokumen.

### 7.4 Log produksi

Pada produksi, log ditulis ke berkas berputar 10 MB dengan lima cadangan. Tingkat akar `WARNING`, tingkat pencatat `dokuvia` `INFO`. Direktori log ditentukan oleh `DOKUVIA_BERKAS_LOG`.

---

## 8. Keamanan Penyimpanan

### 8.1 Lokasi berkas

Berkas disimpan di bawah `MEDIA_ROOT`, di luar direktori kode. Strukturnya:

```
media/
├── masukan/<tahun>/<bulan>/<uuid>.<ekstensi>
└── keluaran/<id-pekerjaan>/<nama-aman>
```

Berkas tidak dapat diakses langsung tanpa melalui tampilan yang memeriksa kepemilikan, kecuali pada mode pengembangan di mana Django menyajikan `MEDIA_URL` secara langsung.

### 8.2 Penyajian media pada produksi

Pada `nginx-dokuvia.conf`, direktori `/media/` disajikan langsung oleh Nginx dengan header `X-Robots-Tag: noindex`. Karena Nginx tidak memeriksa sesi, nama berkas yang tidak dapat ditebak menjadi satu-satunya penghalang.

Ini kelemahan yang perlu dinyatakan terus terang. Untuk penyebaran yang menangani dokumen sensitif, media sebaiknya tidak disajikan langsung oleh Nginx. Sebagai gantinya, gunakan `X-Accel-Redirect` sehingga Django tetap memeriksa kepemilikan sebelum Nginx mengirim berkas.

### 8.3 Masa simpan

Hasil pemrosesan dihapus setelah `MASA_SIMPAN_DOKUMEN_MENIT`, bawaannya 120 menit untuk pengguna tamu. Pengguna terdaftar mendapat masa simpan lebih panjang sesuai `masa_simpan_hasil_jam` pada profilnya, dibatasi oleh `MASA_SIMPAN_HASIL_TERDAFTAR_MENIT`.

Pembersihan dilakukan oleh perintah `bersihkan_pekerjaan` dan oleh tugas Celery berkala. Baris basis data dan berkas fisik dihapus bersama.

### 8.4 Cadangan

Cadangan basis data tanpa cadangan media akan menghasilkan catatan tanpa berkas. Keduanya harus dicadangkan bersama, dan dienkripsi saat disimpan atau dipindahkan. Sandi enkripsi cadangan tidak boleh disimpan pada mesin yang sama dengan cadangannya.

---

## 9. Keamanan Tanda Tangan Digital

Alat `tanda-tangan-pdf` memakai pyhanko untuk menerapkan tanda tangan PAdES dengan sertifikat PKCS#12 milik pengguna.

Poin penting:

- Berkas sertifikat dan sandinya hanya ada di memori selama pemrosesan. Keduanya tidak disimpan.
- Parameter sandi sertifikat memakai penanda rahasia sehingga dihapus setelah pemrosesan.
- `verifikasi-tanda-tangan` memeriksa keutuhan dokumen dan menampilkan nama penanda tangan. Alat ini tidak memverifikasi rantai kepercayaan ke otoritas sertifikat publik, karena hal itu memerlukan daftar pencabutan dan akar kepercayaan yang diperbarui berkala.
- Hasil verifikasi menyatakan `keutuhan: utuh` bila isi dokumen tidak berubah sejak ditandatangani. Ini bukan pernyataan bahwa sertifikatnya diterbitkan oleh otoritas tepercaya.

---

## 10. Batasan yang Diakui

Daftar berikut disusun agar tidak ada kesan bahwa sistem ini kebal.

1. **Penyajian media langsung oleh Nginx tidak memeriksa sesi.** Lihat bagian 8.2.
2. **Pembatasan laju hanya per alamat IP.** Tidak ada pembatasan per akun atau per perangkat.
3. **`unsafe-inline` masih aktif pada CSP.** Alpine.js dan gaya sebaris memerlukannya pada konfigurasi saat ini.
4. **Tidak ada pemindaian antivirus pada unggahan.** Berkas divalidasi tanda tangannya dan diproses oleh pustaka yang mengurai format, tetapi tidak dipindai untuk malware. Untuk penyebaran yang menerima berkas dari publik luas, tambahkan ClamAV pada alur unggahan.
5. **Pustaka pengurai PDF dapat memiliki kerentanan.** pypdf, pypdfium2, dan pyhanko adalah perangkat lunak yang terus diperbarui. Jalankan `pip list --outdated` secara berkala dan perbarui.
6. **Tidak ada autentikasi dua faktor.** Fitur ini belum ada.
7. **Token unduhan tidak kedaluwarsa secara terpisah.** Masa berlakunya mengikuti masa simpan pekerjaan.
8. **Redaksi permanen merasterisasi halaman.** Teks pada halaman yang diredaksi hilang seluruhnya, termasuk bagian yang tidak ditandai. Ini keterbatasan fungsional, bukan keamanan, tetapi penting diketahui agar pengguna tidak kehilangan data.
9. **Tidak ada pembatasan jumlah pekerjaan per pengguna.** Penyalahgunaan sumber daya dibatasi hanya oleh pembatasan laju per IP.
10. **Pencatatan audit tidak tahan terhadap penghapusan oleh administrator.** Administrator basis data dapat menghapus catatan audit. Untuk kebutuhan kepatuhan, log audit perlu dikirim ke sistem terpisah yang hanya dapat ditambah.

---

## 11. Daftar Periksa Sebelum Produksi

- [ ] `DJANGO_SECRET_KEY` diisi nilai acak minimal 50 karakter dan tidak ada pada repositori
- [ ] `DJANGO_DEBUG` bernilai `false`
- [ ] `DJANGO_ALLOWED_HOSTS` berisi domain sebenarnya, bukan `*`
- [ ] `DJANGO_CSRF_TRUSTED_ORIGINS` berisi asal dengan skema `https://`
- [ ] `DJANGO_SETTINGS_MODULE` menunjuk `konfigurasi.pengaturan.produksi`
- [ ] HTTPS aktif dan sertifikat berlaku, HSTS terpasang
- [ ] `DJANGO_EMAIL_HOST` terisi dan pengiriman surel diuji sungguhan
- [ ] `DOKUVIA_GUNAKAN_REDIS_CACHE=true` agar pembatasan laju berlaku lintas proses
- [ ] `DOKUVIA_MODE_ANTREAN=seleri` dengan pekerja Celery berjalan
- [ ] Direktori `media/` tidak dapat diakses langsung, atau `X-Accel-Redirect` dipakai
- [ ] `python manage.py check --deploy` dijalankan dan seluruh peringatan ditinjau
- [ ] Cadangan basis data dan media berjalan serta pernah diuji pemulihannya
- [ ] Akun superuser bawaan diganti atau dihapus setelah data contoh tidak diperlukan
- [ ] Log tidak mengandung data sensitif, diperiksa dengan membaca contoh baris

Perintah pemeriksaan:

```bash
DJANGO_SETTINGS_MODULE=konfigurasi.pengaturan.produksi python manage.py check --deploy
```

---

## 12. Melaporkan Kerentanan

Bila menemukan celah keamanan, jangan membuka issue publik. Hubungi pemilik proyek secara langsung melalui alamat yang tercantum pada halaman Tentang atau profil repositori. Sertakan langkah reproduksi dan dampak yang mungkin terjadi. Laporan akan ditinjau dan, bila valid, diperbaiki sebelum diumumkan.

---

## 13. Bacaan Lanjutan

- [Kebijakan Privasi](KEBIJAKAN_PRIVASI.md) untuk perlakuan data pribadi
- [Arsitektur Sistem](ARSITEKTUR_SISTEM.md) untuk alur data
- [Panduan Deployment](PANDUAN_DEPLOYMENT.md) untuk konfigurasi produksi
- [Panduan Administrator](PANDUAN_ADMINISTRATOR.md) untuk tugas operasional
