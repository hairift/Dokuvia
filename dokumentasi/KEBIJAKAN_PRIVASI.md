# Kebijakan Privasi

Berlaku untuk Dokuvia versi 1.0.0.

Dokumen ini menjelaskan data apa yang diproses Dokuvia, mengapa diproses, berapa lama disimpan, dan hak apa yang dimiliki pengguna. Versi yang tampil pada halaman `/privasi/` adalah ringkasan dari dokumen ini; bila ada perbedaan, dokumen ini yang berlaku sebagai rujukan teknis.

---

## 1. Ringkasan Singkat

- Dokuvia memproses dokumen yang Anda unggah hanya untuk menjalankan alat yang Anda pilih.
- Dokumen tidak dibaca manusia, tidak dianalisis untuk iklan, dan tidak dijual.
- Dokumen dihapus otomatis setelah masa simpan berakhir.
- Anda dapat memakai aplikasi tanpa akun. Dalam mode tamu, tidak ada data akun yang disimpan.
- Anda dapat menghapus akun beserta seluruh data terkait kapan saja.
- Tidak ada pelacakan pihak ketiga, tidak ada iklan, tidak ada cookie analitik.

---

## 2. Data yang Kami Proses

### 2.1 Berkas dokumen

Berkas yang Anda unggah disimpan sementara untuk diproses. Yang dicatat:

| Data | Tujuan | Masa simpan |
| --- | --- | --- |
| Isi berkas asli | Diproses oleh alat yang dipilih | Sampai masa simpan berakhir |
| Berkas hasil | Diunduh oleh Anda | Sampai masa simpan berakhir |
| Nama berkas asli | Ditampilkan pada daftar dan dipakai saat unduhan | Sampai masa simpan berakhir |
| Ukuran dan tipe | Ditampilkan pada status dan riwayat | Sampai masa simpan berakhir |
| Sidik SHA-256 | Memungkinkan Anda memverifikasi keutuhan hasil | Sampai masa simpan berakhir |
| Jumlah halaman | Ditampilkan pada status | Sampai masa simpan berakhir |

Dokumen tidak pernah dibaca oleh manusia, tidak dikirim ke layanan pihak ketiga, dan tidak dipakai untuk melatih model apa pun.

Seluruh pemrosesan berjalan pada server yang menjalankan Dokuvia. Tidak ada layanan awan pihak ketiga yang menerima isi dokumen Anda.

### 2.2 Data akun

Bila Anda membuat akun, yang disimpan:

| Data | Wajib | Tujuan |
| --- | --- | --- |
| Alamat surel | ya | Pengenal masuk dan tujuan tautan atur ulang sandi |
| Nama pengguna | ya | Pengenal alternatif untuk masuk |
| Sandi | ya | Disimpan sebagai hash Argon2id, tidak pernah sebagai teks biasa |
| Nama lengkap | tidak | Ditampilkan pada profil |
| Nama tampilan | tidak | Ditampilkan pada antarmuka |
| Institusi, jabatan | tidak | Ditampilkan pada profil |
| Nomor telepon | tidak | Ditampilkan pada profil |
| Situs web | tidak | Ditampilkan pada profil |
| Avatar | tidak | Ditampilkan pada profil |
| Zona waktu | tidak | Menentukan format waktu yang ditampilkan |
| Bahasa | tidak | Menentukan bahasa antarmuka |
| Tema | tidak | Menentukan tema terang, gelap, atau mengikuti sistem |
| Tanggal gabung | otomatis | Ditampilkan pada profil |
| Waktu masuk terakhir | otomatis | Ditampilkan pada halaman keamanan |

Sandi tidak pernah dapat dibaca oleh siapa pun, termasuk administrator, karena hanya hash satu arah yang tersimpan.

### 2.3 Data teknis

Yang dicatat secara otomatis:

| Data | Tujuan | Dasar |
| --- | --- | --- |
| Alamat IP | Pembatasan laju, catatan audit keamanan | Kepentingan keamanan |
| Agen pengguna peramban | Menampilkan perangkat pada halaman sesi aktif | Keamanan akun |
| Waktu permintaan | Catatan audit dan riwayat | Kepentingan keamanan |
| ID pekerjaan | Menghubungkan status, berkas, dan riwayat | Fungsi aplikasi |
| Kode alat yang dipakai | Riwayat dan statistik pribadi | Fungsi aplikasi |

Data teknis ini tidak dipakai untuk membuat profil perilaku, tidak digabungkan dengan data dari situs lain, dan tidak dibagikan.

### 2.4 Data sesi

Sesi disimpan pada basis data dengan kunci acak. Kuki sesi bersifat `HttpOnly` dan `SameSite=Lax`, sehingga tidak dapat dibaca oleh JavaScript dan tidak dikirim pada permintaan lintas situs.

Untuk pengunjung tanpa akun, dibuat kunci tamu acak yang disimpan pada sesi. Kunci ini hanya dipakai untuk memastikan Anda dapat membuka hasil pekerjaan Anda sendiri, dan tidak dapat dipakai untuk mengidentifikasi Anda di luar aplikasi.

---

## 3. Yang Tidak Kami Proses

Perlu dinyatakan secara tegas, karena hal ini sering tidak jelas pada layanan serupa:

- Tidak ada iklan, dan tidak ada jaringan iklan.
- Tidak ada cookie analitik, piksel pelacak, atau sidik peramban.
- Tidak ada integrasi dengan penyedia identitas pihak ketiga. Tidak ada tombol "masuk dengan" apa pun.
- Tidak ada pengiriman isi dokumen ke layanan kecerdasan buatan pihak ketiga.
- Tidak ada penjualan atau pembagian data ke pihak ketiga untuk tujuan apa pun.
- Tidak ada pembacaan dokumen untuk keperluan selain menjalankan alat yang Anda pilih.

Bila Anda mengunggah dokumen, satu-satunya hal yang terjadi adalah alat yang Anda pilih membaca dokumen itu dan menghasilkan berkas baru.

---

## 4. Masa Simpan

### 4.1 Hasil pemrosesan

| Keadaan | Masa simpan bawaan |
| --- | --- |
| Pengguna tamu tanpa akun | 120 menit |
| Pengguna terdaftar | 168 jam (tujuh hari) |
| Dokumen yang disimpan ke ruang kerja | Sampai dihapus sendiri oleh pengguna |

Nilai ini dapat diubah administrator melalui variabel lingkungan. Masa simpan ditampilkan pada halaman status sebagai hitung mundur, sehingga Anda selalu tahu kapan berkas akan hilang.

Setelah masa simpan berakhir, berkas fisik dihapus dari disk dan catatan pada basis data dihapus. Tidak ada salinan yang tertinggal.

### 4.2 Riwayat

Riwayat pekerjaan disimpan selama akun ada, kecuali Anda mematikan opsi penyimpanan riwayat pada halaman privasi. Bila opsi itu dimatikan, aktivitas baru tidak dicatat.

### 4.3 Catatan audit

Catatan audit keamanan, seperti percobaan masuk yang gagal dan perubahan sandi, disimpan lebih lama karena diperlukan untuk mendeteksi penyalahgunaan. Catatan ini tidak memuat isi dokumen dan tidak ditampilkan kepada pengguna biasa.

### 4.4 Setelah penghapusan akun

Ketika akun dihapus:

- Profil, pengaturan, dan token dihapus segera.
- Pekerjaan dan berkas milik akun dihapus.
- Riwayat aktivitas dihapus.
- Catatan audit yang menyebut akun tetap ada, tetapi keterkaitannya ke pengguna dilepas sehingga tidak dapat dilacak kembali ke orang tertentu.

---

## 5. Batas Ukuran dan Jumlah

Untuk menjaga layanan tetap tersedia bagi semua pengguna, berlaku batas berikut:

| Batas | Nilai bawaan |
| --- | --- |
| Ukuran satu berkas | 50 MB untuk PDF, Word, Excel, PowerPoint, dan ODF; 25 MB untuk gambar; 10 MB untuk teks dan HTML; 5 MB untuk sertifikat |
| Jumlah berkas per pekerjaan | 30 |
| Total unggahan per permintaan | 200 MB |
| Jumlah halaman PDF | 2000 |

Batas ini dapat berbeda pada setiap penyebaran Dokuvia. Nilai yang berlaku pada penyebaran yang Anda gunakan dapat dilihat pada halaman alat yang bersangkutan.

---

## 6. Keamanan

Langkah yang diterapkan untuk melindungi data Anda:

- Sandi disimpan sebagai hash Argon2id dengan parameter yang mengikuti rekomendasi pustaka.
- Seluruh lalu lintas pada produksi melewati HTTPS dengan HSTS.
- Berkas unggahan divalidasi tanda tangan binernya, bukan hanya ekstensinya.
- Berkas disimpan dengan nama acak, bukan nama asli, sehingga tidak dapat ditebak.
- Setiap akses ke pekerjaan dan berkas melewati pemeriksaan kepemilikan.
- Sandi dokumen yang Anda masukkan untuk membuka PDF terkunci hanya ada di memori selama pemrosesan dan dihapus setelahnya.
- Direktori kerja sementara dihapus setelah setiap pekerjaan, termasuk ketika gagal.
- Pembatasan laju mencegah percobaan masuk berulang secara massal.

Rincian teknis lengkap ada pada [Dokumentasi Keamanan](DOKUMENTASI_KEAMANAN.md).

Yang perlu Anda ketahui: tidak ada sistem yang sepenuhnya aman. Bila Anda memproses dokumen yang sangat sensitif, pertimbangkan untuk menjalankan Dokuvia sendiri pada server yang Anda kendalikan. Seluruh kode tersedia di bawah lisensi AGPL-3.0, sehingga Anda bebas memeriksa dan menjalankannya sendiri.

---

## 7. Hak Anda

Anda berhak untuk:

**Melihat data Anda.** Seluruh data akun dapat dilihat pada halaman pengaturan profil. Riwayat pekerjaan dapat dilihat pada halaman riwayat.

**Memperbaiki data Anda.** Nama, institusi, jabatan, nomor telepon, situs web, avatar, zona waktu, bahasa, dan tema dapat diubah sendiri kapan saja.

**Mengubah sandi.** Tersedia pada halaman pengaturan sandi. Seluruh sesi lain dapat dicabut dari halaman keamanan.

**Mematikan pencatatan riwayat.** Tersedia pada halaman pengaturan privasi. Setelah dimatikan, aktivitas baru tidak dicatat.

**Menghapus akun.** Tersedia pada halaman pengaturan privasi. Penghapusan bersifat permanen dan tidak dapat dibatalkan. Seluruh pekerjaan, berkas, dan riwayat milik akun ikut terhapus.

**Menghapus berkas lebih cepat.** Setiap pekerjaan dapat dihapus dari halaman status sebelum masa simpan berakhir. Berkas fisiknya langsung dihapus.

**Memakai tanpa akun.** Mode tamu tidak menyimpan data akun apa pun. Yang tersimpan hanya pekerjaan sementara yang terikat pada sesi peramban, dan hilang ketika sesi berakhir atau masa simpan lewat.

---

## 8. Cookie

Dokuvia hanya memakai cookie yang diperlukan untuk berfungsi.

| Nama | Tujuan | Jenis | Masa berlaku |
| --- | --- | --- | --- |
| `sessionid` | Mengenali sesi Anda dan memverifikasi kepemilikan pekerjaan | Wajib | 14 hari |
| `csrftoken` | Melindungi dari pemalsuan permintaan lintas situs | Wajib | 1 tahun |
| `dokuvia_bahasa` | Mengingat pilihan bahasa | Fungsional | 1 tahun |
| `dokuvia_tema` | Mengingat pilihan tema | Fungsional | 1 tahun |

Tidak ada cookie pihak ketiga. Tidak ada cookie iklan. Tidak ada cookie analitik. Karena itu, tidak ada banner persetujuan cookie: tidak ada yang perlu disetujui selain cookie yang memang diperlukan agar aplikasi berjalan.

---

## 9. Anak di Bawah Umur

Dokuvia tidak ditujukan untuk anak di bawah 13 tahun. Pendaftaran tidak meminta tanggal lahir, dan tidak ada mekanisme verifikasi usia. Bila Anda mengetahui bahwa seorang anak membuat akun, hubungi administrator agar akun tersebut dihapus.

---

## 10. Perubahan Kebijakan

Kebijakan ini dapat diperbarui ketika ada perubahan pada cara aplikasi memproses data. Setiap perubahan dicatat pada [Catatan Perubahan](CHANGELOG.md) beserta tanggalnya.

Bila perubahan bersifat material, misalnya menambah jenis data yang diproses atau mengubah masa simpan secara signifikan, pengguna terdaftar akan diberi tahu melalui notifikasi dalam aplikasi sebelum perubahan berlaku.

Versi yang berlaku selalu tersedia pada halaman `/privasi/` dan pada berkas ini di repositori.

---

## 11. Menjalankan Sendiri

Dokuvia adalah perangkat lunak bebas dengan lisensi GNU AGPL-3.0. Anda dapat menjalankannya pada server sendiri, memeriksa seluruh kodenya, dan mengubahnya sesuai kebutuhan.

Bila Anda menjalankan sendiri, Anda menjadi pengendali data sepenuhnya. Kebijakan ini tidak berlaku pada penyebaran yang Anda kelola; Anda yang menentukan kebijakan privasi untuk pengguna Anda.

Panduan memulai ada pada [Panduan Instalasi](PANDUAN_INSTALASI.md) dan [Panduan Deployment](PANDUAN_DEPLOYMENT.md).

---

## 12. Hubungi Kami

Pertanyaan tentang privasi, permintaan penghapusan data, atau laporan masalah keamanan dapat disampaikan melalui:

- Halaman Tentang pada aplikasi, yang memuat informasi kontak pemelihara
- Alamat repositori proyek: https://github.com/hairift/Dokuvia

Untuk laporan kerentanan keamanan, jangan membuka issue publik. Hubungi pemelihara secara langsung agar perbaikan dapat disiapkan sebelum masalahnya diumumkan.

---

## 13. Dokumen Terkait

- [Dokumentasi Keamanan](DOKUMENTASI_KEAMANAN.md) untuk rincian teknis perlindungan data
- [Dokumentasi Basis Data](DOKUMENTASI_BASIS_DATA.md) untuk struktur data yang disimpan
- [Panduan Pengguna](PANDUAN_PENGGUNA.md) untuk cara menghapus data Anda sendiri
- Halaman `/lisensi/` pada aplikasi untuk ketentuan penggunaan perangkat lunak
