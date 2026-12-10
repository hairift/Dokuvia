# Panduan Pengguna

Panduan ini menjelaskan cara memakai Dokuvia dari sudut pandang pengguna: dari membuka beranda sampai mengunduh hasil, beserta penjelasan setiap alat yang tersedia.

---

## 1. Apa Itu Dokuvia

Dokuvia adalah ruang kerja dokumen. Anda mengunggah berkas, memilih alat, dan mengunduh hasilnya. Seluruh pemrosesan berjalan pada server, tanpa memasang aplikasi tambahan di komputer Anda.

Ada 82 alat dalam tujuh kategori:

| Kategori | Jumlah | Kegunaan |
| --- | --- | --- |
| Atur Halaman | 14 | Menggabung, memisah, memutar, menyusun ulang halaman |
| Konversi | 19 | Mengubah antarformat dokumen |
| Sunting dan Anotasi | 18 | Menambah teks, gambar, bentuk, penanda |
| Kompresi dan Optimasi | 6 | Memperkecil ukuran dan merapikan isi berkas |
| Keamanan Dokumen | 9 | Mengunci, meredaksi, menandatangani, memverifikasi |
| OCR dan Kecerdasan Dokumen | 9 | Mengenali teks pada dokumen pindaian dan mengekstrak isi |
| Alat Lanjutan | 7 | Memeriksa struktur dan mengambil bagian tersembunyi |

---

## 2. Memulai Tanpa Akun

Anda dapat memakai seluruh alat tanpa membuat akun.

1. Buka beranda.
2. Pilih kategori, atau langsung cari alat pada kotak pencarian.
3. Klik alat yang diinginkan.
4. Unggah berkas dan atur parameter.
5. Tekan tombol proses.
6. Tunggu halaman status selesai, lalu unduh hasilnya.

Tanpa akun, hasil disimpan 120 menit. Setelah itu berkas dihapus dan tautannya tidak berlaku lagi. Simpan hasil Anda sebelum masa itu berakhir.

Mode tamu terikat pada sesi peramban. Bila Anda menghapus cookie atau memakai mode penyamaran lalu menutupnya, pekerjaan sebelumnya tidak dapat dibuka lagi.

---

## 3. Membuat Akun

Membuat akun memberi tiga keuntungan:

- Hasil disimpan tujuh hari, bukan dua jam.
- Riwayat pekerjaan tersimpan dan dapat dibuka kembali.
- Ruang kerja untuk menyimpan dokumen pilihan secara permanen.

Langkahnya:

1. Buka `/daftar/`.
2. Isi alamat surel, nama pengguna, dan sandi.
3. Centang persetujuan syarat penggunaan.
4. Kirim formulir.

Sandi minimal 10 karakter. Sandi yang seluruhnya angka, terlalu umum, atau mirip dengan nama Anda akan ditolak beserta penjelasan alasannya.

Setelah mendaftar, Anda dapat langsung memakai aplikasi. Verifikasi surel diperlukan agar tautan atur ulang sandi dapat dikirim, tetapi tidak menghalangi pemakaian.

### 3.1 Melihat sandi yang diketik

Setiap kolom sandi memiliki ikon mata di sisi kanan. Klik ikon itu untuk menampilkan sandi yang sedang Anda ketik, klik lagi untuk menyembunyikannya. Ini berguna untuk memastikan tidak ada salah ketik sebelum mengirim formulir.

Fitur ini tersedia pada seluruh kolom sandi: masuk, daftar, ubah sandi, atur ulang sandi, dan kolom sandi dokumen pada alat PDF.

### 3.2 Lupa sandi

1. Buka `/lupa-sandi/`.
2. Masukkan alamat surel Anda.
3. Buka tautan yang dikirim ke surel tersebut.
4. Tetapkan sandi baru.

Tautan berlaku satu jam dan hanya dapat dipakai sekali.

Bila server surel belum dikonfigurasi administrator, halaman akan menyatakan hal itu terus terang dan tidak akan mengklaim surel sudah dikirim. Pada mode pengembangan, tautan ditampilkan langsung pada halaman agar dapat diuji.

---

## 4. Anatomi Halaman Alat

Setiap halaman alat memiliki susunan yang sama.

**Judul dan ringkasan.** Menjelaskan apa yang dilakukan alat dalam satu kalimat.

**Area unggah.** Menyeret berkas ke area ini atau mengkliknya akan membuka dialog pemilihan berkas. Alat yang menerima banyak berkas menampilkan daftar berkas yang sudah dipilih beserta tombol untuk menghapusnya dari daftar.

**Parameter.** Kendali yang muncul di sini dibangkitkan dari definisi alat. Jenisnya dapat berupa kotak teks, kotak angka, daftar pilihan, sakelar, pemilih warna, atau pemilih area.

**Catatan.** Bila alat memiliki keterbatasan penting, catatan ditampilkan di sini. Bacalah sebelum memproses, terutama untuk alat redaksi dan konversi Office.

**Tombol proses.** Mengirim berkas dan parameter.

**Pratinjau halaman.** Untuk alat yang bekerja per halaman, pratinjau kecil setiap halaman ditampilkan agar Anda dapat memilih nomor halaman dengan melihat, bukan menebak.

---

## 5. Halaman Status

Setelah memproses, Anda dibawa ke halaman status.

**Selama berjalan.** Bilah kemajuan menampilkan persentase dan tahap terakhir, misalnya "Menyiapkan dokumen" atau "Memverifikasi berkas hasil". Halaman memperbarui dirinya sendiri, jadi tidak perlu memuat ulang.

**Setelah selesai.** Daftar berkas hasil muncul dengan nama, ukuran, dan tombol unduh. Bila hasilnya lebih dari satu berkas, tersedia juga satu arsip ZIP berisi semuanya.

**Hitung mundur.** Sisa waktu sebelum hasil dihapus ditampilkan pada halaman. Simpan berkas sebelum hitungan habis.

**Tombol hapus.** Menghapus pekerjaan beserta berkas fisiknya segera, tanpa menunggu masa simpan berakhir. Gunakan ini untuk dokumen yang tidak ingin Anda tinggalkan di server.

**Tombol batal.** Hanya berpengaruh pada pekerjaan yang masih menunggu. Pekerjaan yang sudah berjalan tidak dapat dihentikan dari antarmuka.

**Membuka hasil.** Hasil PDF dapat langsung dibuka pada pembaca bawaan atau penyunting, tanpa mengunduh lebih dulu.

---

## 6. Pembaca Dokumen

Klik "Buka" pada hasil PDF untuk membuka pembaca.

Fitur pembaca:

- Gulir berkelanjutan dengan render halaman bertahap.
- Pencarian teks di seluruh dokumen. Hasil pencarian disorot pada halaman yang sesuai.
- Lompat ke halaman tertentu melalui kotak nomor halaman.
- Perbesar dan perkecil.
- Panel informasi dokumen: jumlah halaman, ukuran, orientasi, dan metadata.
- Unduh berkas asli.

Pencarian hanya menemukan teks yang benar-benar ada pada lapisan teks dokumen. Untuk dokumen hasil pindaian tanpa lapisan teks, pencarian tidak akan menemukan apa pun. Gunakan alat OCR terlebih dahulu.

---

## 7. Penyunting Dokumen

Penyunting memungkinkan penambahan cepat tanpa membuat pekerjaan terpisah.

1. Buka dokumen pada penyunting.
2. Pilih jenis suntingan: teks, gambar, atau bentuk.
3. Klik pada halaman untuk menempatkan suntingan.
4. Atur isi, ukuran, warna, dan posisi.
5. Tekan "Terapkan".

Penyunting tidak mengubah berkas asli. Setiap penerapan membuat pekerjaan baru dengan berkas hasil baru, sehingga berkas asli tetap utuh dan dapat dipakai lagi.

Untuk suntingan yang lebih rumit, misalnya banyak anotasi sekaligus atau penanda pada area teks tertentu, gunakan alat pada kategori Sunting dan Anotasi.

---

## 8. Ruang Kerja

Ruang kerja menyimpan dokumen pilihan Anda secara permanen, melewati masa simpan biasa.

**Menyimpan.** Dari halaman status atau pembaca, tekan "Simpan ke ruang kerja". Beri nama tampilan yang mudah dikenali.

**Label.** Setiap dokumen dapat diberi satu label untuk penyaringan, misalnya "Klien A" atau "Arsip 2026".

**Favorit.** Tandai dokumen penting agar muncul di atas daftar.

**Catatan.** Tambahkan catatan bebas pada setiap dokumen.

**Membuka.** Membuka dokumen dari ruang kerja membuka pembaca, bukan mengunduh.

**Menghapus.** Menghapus dari ruang kerja menghapus entri dan berkas fisiknya.

Ruang kerja hanya tersedia untuk pengguna terdaftar. Mode tamu tidak memiliki ruang kerja, karena tidak ada akun untuk menautkan dokumen.

---

## 9. Riwayat

Halaman riwayat menampilkan dua hal.

**Daftar pekerjaan.** Setiap pekerjaan beserta alat, waktu, status, dan tautan ke halaman status. Pekerjaan yang sudah kedaluwarsa tetap tampil sebagai catatan, tetapi berkasnya tidak dapat diunduh lagi.

**Catatan aktivitas.** Peristiwa seperti masuk, mengunggah, memproses, mengunduh, dan mengubah pengaturan.

Bila Anda mematikan penyimpanan riwayat pada halaman privasi, aktivitas baru tidak dicatat. Riwayat yang sudah ada tetap tersimpan sampai Anda menghapusnya.

---

## 10. Dasbor

Dasbor menampilkan ringkasan pemakaian Anda:

- Jumlah pekerjaan, berapa yang selesai, gagal, dan sedang berjalan.
- Total halaman yang pernah diproses.
- Total ukuran yang pernah diproses.
- Grafik pekerjaan per status, per alat, dan per kategori.
- Grafik empat belas hari terakhir.

Angka pada dasbor dihitung dari pekerjaan milik Anda sendiri, bukan dari seluruh pengguna sistem.

---

## 11. Pengaturan Akun

### 11.1 Profil

Nama tampilan, institusi, jabatan, nomor telepon, situs web, avatar, dan zona waktu. Nama tampilan dipakai pada sapaan di antarmuka dan pada badan surel.

### 11.2 Sandi

Mengubah sandi memerlukan sandi lama. Setelah sandi berubah, sesi pada perangkat lain tetap aktif sampai Anda mencabutnya dari halaman keamanan.

### 11.3 Tampilan

Tema terang, gelap, atau mengikuti sistem. Bahasa Indonesia atau Inggris. Keduanya tersimpan pada akun sehingga berlaku pada perangkat mana pun Anda masuk.

Tema juga dapat diubah dari bilah navigasi tanpa membuka pengaturan, dan pilihan itu tetap tersimpan.

### 11.4 Keamanan

Menampilkan daftar sesi aktif: perangkat, alamat IP, waktu mulai, dan aktivitas terakhir. Setiap sesi dapat dicabut satu per satu. Mencabut sesi lain berguna bila Anda lupa keluar pada komputer bersama.

### 11.5 Privasi

Mematikan pencatatan riwayat. Menghapus akun beserta seluruh data terkait.

Penghapusan akun bersifat permanen. Tidak ada masa tenggang dan tidak ada pemulihan.

---

## 12. Penjelasan Setiap Alat

### 12.1 Atur Halaman (14 alat)

| Alat | Kegunaan |
| --- | --- |
| Ambil Rentang Halaman | Menyalin rentang halaman berurutan ke dokumen baru |
| Atur Halaman | Menyusun ulang urutan halaman dengan pratinjau visual |
| Balik Urutan Halaman | Membalik urutan seluruh halaman dari akhir ke awal |
| Duplikat Halaman | Menggandakan halaman tertentu tepat setelah aslinya |
| Ekstrak Halaman | Mengambil halaman tertentu menjadi dokumen baru |
| Gabungkan PDF | Menyatukan beberapa PDF menjadi satu berkas |
| Hapus Halaman | Membuang halaman yang tidak diperlukan |
| Pisahkan PDF | Memecah satu dokumen menjadi beberapa berkas |
| Potong Halaman | Memangkas margin atau area tertentu |
| Putar Halaman | Memutar seluruh atau sebagian halaman 90, 180, atau 270 derajat |
| Susun Ulang Halaman | Menentukan urutan manual termasuk pengulangan |
| Tambah Halaman Kosong | Menyisipkan halaman kosong pada posisi tertentu |
| Ubah Orientasi | Mengubah halaman menjadi lanskap atau potret |
| Ubah Ukuran Halaman | Menyamakan ukuran seluruh halaman ke standar tertentu |

Catatan pemakaian: nomor halaman dimulai dari 1, bukan 0. Rentang ditulis seperti `1-5` atau `1,3,7-9`. Halaman yang tidak ada akan dilaporkan sebagai galat, bukan diabaikan diam-diam.

### 12.2 Konversi (19 alat)

**Ke PDF:**

| Alat | Masukan |
| --- | --- |
| Word ke PDF | DOCX, DOC, RTF, ODT |
| Excel ke PDF | XLSX, XLS, CSV, ODS |
| PowerPoint ke PDF | PPTX, PPT, ODP |
| OpenDocument ke PDF | ODT, ODS, ODP, ODG |
| HTML ke PDF | HTML, HTM |
| Teks ke PDF | TXT, MD, CSV, JSON |
| Gambar ke PDF | JPG, PNG, WebP, TIFF, BMP, GIF |
| JPG ke PDF | JPG, JPEG |
| PNG ke PDF | PNG |

**Dari PDF:**

| Alat | Hasil |
| --- | --- |
| PDF ke Word | Dokumen DOCX yang dapat disunting |
| PDF ke Excel | Lembar kerja berisi teks dan tabel |
| PDF ke PowerPoint | Satu slide per halaman |
| PDF ke Teks | Berkas TXT berisi seluruh teks |
| PDF ke Markdown | Berkas MD siap dipakai pada dokumentasi |
| PDF ke HTML | Halaman HTML yang dapat dibuka peramban |
| PDF ke JSON | Struktur dokumen dalam JSON |
| PDF ke PNG | Satu PNG per halaman, latar transparan |
| PDF ke JPG | Satu JPG per halaman |
| PDF ke PDF/A | Dokumen siap pengarsipan jangka panjang |

Catatan penting: konversi dari Word, Excel, PowerPoint, dan OpenDocument memerlukan LibreOffice pada server. Bila belum terpasang, alat akan menampilkan pesan yang jelas bahwa mesin konversi tidak tersedia, bukan gagal tanpa penjelasan.

Konversi PDF ke Word menghasilkan teks yang dapat disunting, tetapi tata letak kompleks tidak akan sama persis. Ini keterbatasan sifat konversi dari format tetap ke format mengalir, bukan kesalahan alat.

Konversi PDF ke PowerPoint menghasilkan slide berisi gambar halaman, bukan teks yang dapat disunting. Tujuannya agar tampilan tetap sama seperti aslinya.

### 12.3 Sunting dan Anotasi (18 alat)

| Alat | Kegunaan |
| --- | --- |
| Tambah Teks | Menyisipkan teks baru pada halaman |
| Tambah Gambar | Menempelkan logo atau gambar |
| Tambah Bentuk | Menggambar persegi, elips, atau garis |
| Tambah Tautan | Membuat area yang dapat diklik menuju alamat tertentu |
| Gambar Bebas | Menggores catatan tangan pada halaman |
| Watermark | Memberi tanda air teks atau gambar pada seluruh halaman |
| Nomor Halaman | Menambahkan nomor halaman dengan format dan posisi pilihan |
| Header dan Footer | Menambahkan teks kepala dan kaki halaman |
| Sorot Teks | Menandai bagian penting dengan sorotan berwarna |
| Garis Bawah | Memberi garis bawah pada area teks |
| Coret Teks | Menandai teks yang dicoret |
| Catatan Lengket | Menambahkan catatan kecil yang menempel pada halaman |
| Komentar | Menyisipkan komentar pada area tertentu |
| Hapus Anotasi | Membersihkan komentar, sorotan, dan catatan |
| Ratakan Anotasi | Menjadikan anotasi bagian permanen dari halaman |
| Sunting Metadata | Mengubah judul, penulis, subjek, kata kunci |
| Buat Kolom Formulir | Menambahkan kolom teks atau kotak centang |
| Isi Formulir PDF | Mengisi kolom formulir interaktif yang sudah ada |

Catatan pemakaian: sorotan, garis bawah, dan coretan dihasilkan sebagai anotasi PDF yang sesungguhnya, bukan sebagai gambar. Karena itu, ketiganya dapat dihapus dengan Hapus Anotasi dan dapat dijadikan permanen dengan Ratakan Anotasi.

Alat penanda memerlukan koordinat area. Gunakan pratinjau halaman untuk menentukan posisi, lalu masukkan koordinat dalam satuan poin. Satu inci sama dengan 72 poin. Halaman A4 berukuran 595 kali 842 poin.

### 12.4 Kompresi dan Optimasi (6 alat)

| Alat | Kegunaan |
| --- | --- |
| Kompres PDF | Memperkecil ukuran berkas dengan tingkat kompresi pilihan |
| Optimasi Gambar | Mengompres ulang gambar di dalam PDF tanpa mengubah tata letak |
| Kurangi Resolusi | Menurunkan resolusi seluruh halaman dengan render ulang |
| Hapus Metadata | Membersihkan informasi penulis, perangkat, dan jejak lainnya |
| Perbaiki PDF | Mencoba memulihkan struktur dokumen yang rusak |
| Ratakan PDF | Menggabungkan lapisan formulir dan anotasi menjadi satu lapisan |

Catatan pemakaian: kompresi selalu mengurangi ukuran, tetapi berapa banyak bergantung pada isi dokumen. PDF berisi teks saja tidak akan banyak mengecil, karena teks memang sudah kecil. PDF berisi banyak foto akan mengecil jauh lebih banyak.

Kurangi Resolusi merender ulang halaman menjadi gambar, sehingga teks pada hasilnya tidak lagi dapat dipilih atau dicari. Gunakan hanya bila ukuran berkas lebih penting daripada kemampuan mencari.

### 12.5 Keamanan Dokumen (9 alat)

| Alat | Kegunaan |
| --- | --- |
| Kunci PDF | Melindungi dokumen dengan sandi agar hanya dapat dibuka pemiliknya |
| Buka Kunci PDF | Menghapus sandi dari dokumen yang Anda miliki atau berhak kelola |
| Enkripsi Lanjutan | Menerapkan enkripsi AES-256 dengan izin akses terperinci |
| Atur Izin Dokumen | Mengubah izin cetak, salin, dan sunting tanpa mengubah sandi buka |
| Redaksi Permanen | Menghapus isi area tertentu secara permanen |
| Tanda Tangan Digital | Menerapkan tanda tangan digital dengan sertifikat yang Anda miliki |
| Verifikasi Tanda Tangan | Memeriksa keberadaan dan keabsahan tanda tangan |
| Verifikasi Integritas | Menghitung sidik digital dan memeriksa keutuhan berkas |
| Bandingkan Dokumen | Menemukan perbedaan teks antara dua versi |

Catatan penting untuk Redaksi Permanen: alat ini merender halaman menjadi gambar lalu menutup area yang ditandai. Akibatnya, seluruh teks pada halaman yang diredaksi hilang, bukan hanya bagian yang ditandai. Bila Anda perlu mempertahankan teks lain pada halaman yang sama, pertimbangkan untuk memisahkan halaman tersebut lebih dulu, atau terima bahwa halaman itu menjadi gambar.

Catatan penting untuk Buka Kunci: alat ini hanya boleh dipakai pada dokumen yang Anda miliki atau berhak kelola. Menggunakannya pada dokumen milik orang lain tanpa izin dapat melanggar hukum.

Catatan penting untuk Tanda Tangan Digital: diperlukan berkas sertifikat PKCS#12 dengan ekstensi `.p12` atau `.pfx` beserta sandinya. Sandi sertifikat tidak disimpan setelah pemrosesan selesai.

### 12.6 OCR dan Kecerdasan Dokumen (9 alat)

| Alat | Kegunaan |
| --- | --- |
| OCR PDF | Mengenali teks pada dokumen pindaian dan menghasilkan berkas teks |
| PDF Dapat Dicari | Menambahkan lapisan teks tak terlihat agar dokumen dapat dicari |
| PDF ke JSON (OCR) | Menghasilkan JSON terstruktur dari dokumen pindaian |
| PDF ke Markdown (OCR) | Mengubah dokumen pindaian menjadi Markdown |
| Ekstrak Teks | Mengambil teks dari lapisan dokumen tanpa OCR |
| Ekstrak Tabel | Mengenali tabel dan mengekspor ke CSV atau Excel |
| Ekstrak Gambar | Mengambil seluruh gambar yang tertanam |
| Ekstrak Metadata | Mengekspor metadata dokumen ke JSON |
| Teks per Halaman | Memisahkan hasil ekstraksi teks untuk setiap halaman |

Catatan pemakaian: OCR memerlukan Tesseract pada server. Bahasa yang dikenali bergantung pada data bahasa yang terpasang, bawaannya Indonesia dan Inggris.

PDF Dapat Dicari adalah pilihan terbaik untuk dokumen pindaian yang ingin Anda baca dan cari. Hasilnya tetap terlihat sama, tetapi teksnya dapat dipilih, dicari, dan disalin.

Ekstrak Tabel bekerja dengan menganalisis posisi teks pada halaman. Tabel dengan garis pemisah jelas akan dikenali dengan baik. Tabel tanpa garis, atau dengan sel bergabung yang rumit, mungkin dikenali sebagian. Periksa hasilnya sebelum dipakai.

### 12.7 Alat Lanjutan (7 alat)

| Alat | Kegunaan |
| --- | --- |
| Informasi Dokumen | Meringkas jumlah halaman, ukuran, dan properti teknis |
| Inspektur Metadata | Menampilkan seluruh metadata dan struktur internal |
| Ekstrak Lampiran | Mengambil berkas yang tertanam sebagai lampiran |
| Pratinjau Halaman | Menghasilkan gambar pratinjau seluruh halaman dalam satu ZIP |
| Validasi PDF/A | Memeriksa kesesuaian dengan standar pengarsipan |
| Pindai ke PDF | Menyusun hasil pindaian kamera menjadi PDF |
| Susun Gambar ke PDF | Mengatur banyak gambar menjadi PDF dengan tata letak rapi |

---

## 13. Tips dan Kebiasaan Baik

**Periksa hasil sebelum menghapus asli.** Selalu buka berkas hasil dan pastikan isinya sesuai harapan sebelum Anda membuang berkas asli.

**Simpan hasil penting ke ruang kerja.** Hasil biasa dihapus setelah masa simpan berakhir. Bila dokumen itu penting, simpan ke ruang kerja.

**Gunakan pratinjau untuk alat per halaman.** Menentukan nomor halaman dengan melihat pratinjau jauh lebih cepat daripada membuka dokumen di aplikasi lain.

**Perhatikan satuan.** Koordinat dan ukuran pada sebagian alat memakai poin, bukan piksel atau milimeter. Satu inci sama dengan 72 poin, satu milimeter sama dengan sekitar 2,83 poin.

**Gabungkan sebelum mengompres.** Menggabung beberapa dokumen lalu mengompres sekali menghasilkan berkas yang lebih rapi daripada mengompres satu per satu.

**Jangan mengunci dokumen tanpa mencatat sandinya.** Sandi dokumen tidak disimpan di mana pun oleh Dokuvia. Bila Anda lupa, dokumen itu tidak dapat dibuka kembali.

**Untuk dokumen sangat sensitif, jalankan sendiri.** Dokuvia adalah perangkat lunak bebas. Anda dapat menjalankannya pada server yang Anda kendalikan sepenuhnya.

---

## 14. Pertanyaan yang Sering Diajukan

**Apakah dokumen saya dibaca manusia?** Tidak. Dokumen hanya diproses oleh program.

**Berapa lama hasil saya disimpan?** Dua jam untuk tamu, tujuh hari untuk pengguna terdaftar, permanen bila disimpan ke ruang kerja.

**Apakah ada batas jumlah pemakaian?** Ada pembatasan laju untuk mencegah penyalahgunaan: 30 unggahan per menit per alamat IP. Pemakaian normal tidak akan mencapai batas ini.

**Mengapa alat konversi Word gagal?** Server belum memasang LibreOffice. Hubungi administrator. Alat akan menampilkan pesan yang jelas, bukan gagal tanpa penjelasan.

**Mengapa pencarian pada pembaca tidak menemukan apa pun?** Dokumen kemungkinan hasil pindaian tanpa lapisan teks. Jalankan OCR atau PDF Dapat Dicari terlebih dahulu.

**Bisakah saya memakai Dokuvia di ponsel?** Ya. Antarmuka menyesuaikan ukuran layar, dan seluruh alat dapat dipakai dari peramban ponsel.

**Apakah ada aplikasi desktop?** Tidak. Dokuvia berjalan di peramban. Namun manifest aplikasi web progresif tersedia, sehingga Anda dapat menambahkannya ke layar utama ponsel.

**Bagaimana cara menghapus seluruh data saya?** Buka pengaturan privasi, lalu pilih hapus akun. Seluruh pekerjaan, berkas, dan riwayat ikut terhapus.

**Apakah hasil pemrosesan dapat dipulihkan setelah dihapus?** Tidak. Penghapusan bersifat permanen dan tidak ada cadangan yang disimpan untuk pengguna.

---

## 15. Bacaan Lanjutan

- [Daftar Fitur](DAFTAR_FITUR.md) untuk rincian teknis setiap alat
- [Kebijakan Privasi](KEBIJAKAN_PRIVASI.md) untuk perlakuan data Anda
- [Matriks Kelengkapan Fitur](MATRIKS_KELENGKAPAN_FITUR.md) untuk status nyata setiap kemampuan

## 16. Tangkapan Layar Aplikasi

Gambar berikut diambil dari aplikasi yang berjalan sungguhan dan disimpan pada
direktori `dokumentasi/gambar/`:

- `beranda.png`: halaman depan dengan statistik dan kategori alat
- `katalog-alat.png`: daftar seluruh alat beserta pencarian dan penyaringan
- `detail-alat-gabung.png`: formulir alat Gabungkan PDF
- `detail-alat-sorot.png`: formulir alat Sorot Teks dengan pratinjau halaman
- `masuk.png` dan `daftar.png`: halaman autentikasi beserta tombol lihat sandi
- `dasbor.png`: ringkasan pekerjaan dan grafik aktivitas
- `riwayat.png`: daftar pekerjaan yang pernah dijalankan
- `ruang-kerja.png`: dokumen yang disimpan permanen
- `status-pekerjaan.png`: halaman status dengan berkas hasil dan tombol unduh
- `pembaca-pdf.png`: pembaca dengan dokumen yang benar-benar terbuka
- `penyunting-pdf.png`: antarmuka penyuntingan halaman
- `dokumentasi.png` dan `dokumentasi-panduan.png`: indeks dan isi dokumentasi
- `tentang.png`, `privasi.png`, `pengaturan-profil.png`
- `beranda-tema-gelap.png`: tampilan dengan tema gelap

