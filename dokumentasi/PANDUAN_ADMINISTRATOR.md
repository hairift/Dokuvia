# Panduan Administrator

Panduan ini untuk orang yang bertanggung jawab menjalankan Dokuvia: memasang, mengawasi, memelihara, dan menangani masalah.

Untuk memasang dari awal, lihat [Panduan Instalasi](PANDUAN_INSTALASI.md). Untuk menyiapkan produksi, lihat [Panduan Deployment](PANDUAN_DEPLOYMENT.md). Dokumen ini berfokus pada tugas sehari-hari setelah sistem berjalan.

---

## 1. Perintah Manajemen

Dokuvia menyediakan lima perintah manajemen. Tiga di antaranya khusus untuk operasional.

### 1.1 `periksa_mesin`

Melaporkan ketersediaan seluruh program luar dan pustaka yang dibutuhkan.

```bash
python manage.py periksa_mesin
```

Yang diperiksa:

| Komponen | Keterangan |
| --- | --- |
| LibreOffice | Diperlukan untuk konversi Word, Excel, PowerPoint, ODF, dan HTML |
| Tesseract | Diperlukan untuk seluruh alat OCR |
| pypdf | Manipulasi struktur PDF |
| pypdfium2 | Rendering dan pembacaan posisi teks |
| reportlab | Pembuatan lapisan teks dan halaman baru |
| Pillow | Pengolahan gambar |
| python-docx | Konversi PDF ke Word |
| openpyxl | Konversi PDF ke Excel |
| python-pptx | Konversi PDF ke PowerPoint |
| pyhanko | Tanda tangan digital PAdES |
| PostgreSQL | Versi server basis data |
| Redis | Koneksi antrean, bila dipakai |

Jalankan perintah ini pertama kali setelah pemasangan, lalu setiap kali ada alat yang melaporkan "mesin tidak tersedia".

### 1.2 `bersihkan_pekerjaan`

Menghapus pekerjaan yang sudah melewati masa simpan, beserta berkas fisiknya.

```bash
# Melihat apa yang akan dihapus, tanpa menghapus
python manage.py bersihkan_pekerjaan --dry-run

# Menghapus pekerjaan yang kedaluwarsa
python manage.py bersihkan_pekerjaan

# Menghapus pekerjaan yang lebih tua dari 30 hari, terlepas dari status kedaluwarsa
python manage.py bersihkan_pekerjaan --hari 30
```

Perintah ini juga membersihkan pekerjaan yang tersangkut pada status `menunggu` atau `antrean` lebih dari 24 jam, karena pekerjaan seperti itu tidak akan pernah dijalankan.

Penghapusan dilakukan dalam bongkahan 200 baris agar tidak mengunci tabel terlalu lama. Aman dijalankan saat aplikasi melayani permintaan.

Jadwalkan melalui cron setiap jam:

```
0 * * * * cd /srv/dokuvia && .venv/bin/python manage.py bersihkan_pekerjaan >> /var/log/dokuvia/bersih.log 2>&1
```

Bila memakai Celery, tugas `bersihkan_dokumen_kedaluwarsa` sudah berjalan setiap lima menit, sehingga cron tidak diperlukan.

### 1.3 `isi_data_contoh`

Membuat akun demo beserta pekerjaan nyata untuk keperluan demonstrasi atau pengujian tampilan.

```bash
python manage.py isi_data_contoh
```

Bawaan: surel `demo@dokuvia.app`, sandi `DokuviaDemo2026`. Perintah ini menjalankan empat pekerjaan sungguhan melalui mesin pemrosesan, sehingga data yang dihasilkan benar-benar ada, bukan data palsu.

Opsi:

```bash
python manage.py isi_data_contoh --surel admin@contoh.id --sandi SandiKuat2026
python manage.py isi_data_contoh --bersihkan
```

Jangan jalankan perintah ini pada produksi yang sudah berisi data pengguna sungguhan. Bila hanya ingin menguji tampilan, jalankan pada basis data terpisah.

### 1.4 `createsuperuser`

Membuat akun administrator.

```bash
python manage.py createsuperuser
```

### 1.5 Perintah bawaan Django yang sering dipakai

```bash
python manage.py migrate                 # menerapkan migrasi
python manage.py collectstatic           # mengumpulkan aset statis
python manage.py check --deploy          # memeriksa kesiapan produksi
python manage.py shell                   # konsol interaktif
python manage.py dbshell                 # konsol basis data
python manage.py showmigrations          # daftar migrasi dan statusnya
```

---

## 2. Panel Administrasi

Panel admin tersedia pada `/admin/` dan hanya dapat diakses pengguna dengan `is_staff` bernilai benar.

### 2.1 Pengguna

Daftar pengguna menampilkan surel, nama pengguna, nama lengkap, status verifikasi surel, status aktif, status staf, dan tanggal gabung. Penyaringan tersedia berdasarkan status aktif, status staf, verifikasi surel, bahasa, dan tema.

Halaman detail pengguna menyatukan profil pada halaman yang sama, sehingga data pribadi dan preferensi dapat dilihat tanpa berpindah halaman.

Tindakan yang tersedia:

- Menonaktifkan akun dengan menghapus centang `is_active`. Akun nonaktif tidak dapat masuk, tetapi datanya tetap ada.
- Memberi hak staf agar dapat membuka panel admin.
- Mengubah sandi pengguna. Gunakan hanya bila pengguna benar-benar kehilangan akses, dan minta pengguna segera menggantinya.
- Menghapus akun. Tindakan ini menghapus profil, token, sesi, dan pekerjaan terkait.

### 2.2 Sesi aktif

Menampilkan sesi yang sedang berjalan beserta perangkat, alamat IP, dan aktivitas terakhir. Berguna untuk menyelidiki akses yang mencurigakan.

Untuk mencabut sesi, gunakan antarmuka pengguna pada halaman keamanan, atau hapus baris pada tabel `django_session` melalui panel admin.

### 2.3 Token

Token atur ulang sandi dan token verifikasi surel dapat dilihat pada panel admin, tetapi hanya sidiknya. Token mentah tidak tersimpan, sehingga tidak dapat ditampilkan kembali.

Yang dapat dilakukan: memeriksa apakah token sudah dipakai, kapan kedaluwarsa, dan untuk pengguna mana. Bila pengguna melaporkan tautan tidak berfungsi, periksa apakah token sudah melewati `kedaluwarsa_pada` atau sudah memiliki `digunakan_pada`.

### 2.4 Model lain

Model berikut juga terdaftar pada panel admin: `CatatanAudit`, `KonfigurasiSistem`, `KonfigurasiAlat`, `PekerjaanPemrosesan`, `BerkasDokumen`, `DokumenRuangKerja`, `RiwayatAktivitas`, dan `Notifikasi`.

Untuk `PekerjaanPemrosesan`, jangan mengubah status secara manual kecuali dalam keadaan darurat. Status yang diubah manual dapat membuat berkas dan catatan menjadi tidak sinkron. Gunakan perintah `bersihkan_pekerjaan` untuk membersihkan.

---

## 3. Mengelola Alat

### 3.1 Menonaktifkan alat

Buat atau ubah baris pada tabel `konfigurasi_alat` melalui panel admin:

| Kolom | Isi |
| --- | --- |
| `kode_alat` | Kode alat, misalnya `word-ke-pdf` |
| `aktif` | Hapus centang untuk menonaktifkan |
| `batas_ukuran_berkas` | Batas khusus alat ini dalam byte, kosongkan untuk memakai batas global |
| `batas_jumlah_berkas` | Batas jumlah berkas khusus alat ini |
| `urutan` | Urutan tampil pada katalog, bawaan 100 |
| `catatan_internal` | Alasan penonaktifan, hanya terlihat administrator |

Alat yang dinonaktifkan tetap muncul di katalog dengan penanda tidak tersedia. Pengguna yang mencoba memakainya mendapat penjelasan, bukan halaman 404. Ini disengaja agar tautan lama tetap memberi jawaban yang jelas.

Skenario pemakaian: menonaktifkan seluruh alat konversi Office ketika LibreOffice sedang bermasalah, tanpa perlu melakukan deployment ulang.

### 3.2 Memeriksa kelengkapan registri

```bash
python manage.py shell -c "from aplikasi.pemrosesan.registri import periksa_kelengkapan; import json; print(json.dumps(periksa_kelengkapan(), indent=2))"
```

Hasil yang diharapkan: `alat_tanpa_layanan` dan `layanan_tanpa_alat` keduanya berupa daftar kosong. Bila tidak kosong, ada alat yang terdaftar tanpa implementasi, atau implementasi yang menunjuk kode alat yang salah. Ini kesalahan pengembangan, bukan kesalahan konfigurasi.

Jumlah alat juga dilaporkan pada `/kesehatan/` sebagai `registri_alat.jumlah_alat`. Nilai yang benar untuk versi 1.0.0 adalah 82.

---

## 4. Pengawasan

### 4.1 Pemeriksaan kesehatan

```bash
curl -s http://localhost:8000/kesehatan/ | python -m json.tool
```

Kode status 200 berarti sehat, 503 berarti ada komponen yang gagal. Yang memengaruhi status hanya basis data dan penyimpanan. Ketiadaan LibreOffice atau Tesseract tidak membuat layanan dianggap tidak sehat, karena aplikasi tetap berfungsi untuk alat lain.

Untuk pemantauan otomatis, gunakan `/kesehatan/` sebagai target pemeriksaan. `HEALTHCHECK` pada Dockerfile sudah memakainya.

### 4.2 Yang perlu dipantau

| Metrik | Cara memantau | Ambang perhatian |
| --- | --- | --- |
| Ketersediaan | `/kesehatan/` | Kode selain 200 |
| Ruang disk `media/` | `df -h` | Di bawah 20 persen tersisa |
| Jumlah pekerjaan menunggu | Kueri basis data | Bertambah terus tanpa turun |
| Pekerjaan gagal | Kueri basis data | Lonjakan mendadak |
| Waktu pemrosesan | Kolom `selesai_pada` dikurangi `dimulai_pada` | Mendekati 300 detik |
| Ukuran log | `ls -lh /var/log/dokuvia/` | Berkas tunggal di atas 10 MB berarti rotasi gagal |
| Koneksi Redis | `redis-cli ping` | Tidak menjawab `PONG` |

Kueri untuk memeriksa antrean:

```sql
SELECT status, COUNT(*) FROM pekerjaan_pemrosesan
WHERE dibuat_pada > now() - interval '1 hour'
GROUP BY status ORDER BY COUNT(*) DESC;
```

Kueri untuk mencari pekerjaan yang lambat:

```sql
SELECT id, kode_alat, selesai_pada - dimulai_pada AS durasi
FROM pekerjaan_pemrosesan
WHERE status = 'selesai' AND selesai_pada IS NOT NULL
ORDER BY durasi DESC LIMIT 20;
```

### 4.3 Log

Pada produksi, log ditulis ke `DOKUVIA_BERKAS_LOG`, bawaannya `/var/log/dokuvia/dokuvia.log`, dengan rotasi 10 MB dan lima cadangan.

Tingkat akar `WARNING`, tingkat pencatat `dokuvia` `INFO`. Artinya, aktivitas internal aplikasi tercatat, tetapi peringatan pustaka pihak ketiga tidak membanjiri log.

Mencari galat:

```bash
grep -i "gagal\|error\|exception" /var/log/dokuvia/dokuvia.log | tail -50
```

Mencari galat satu pekerjaan:

```bash
grep "<id-pekerjaan>" /var/log/dokuvia/dokuvia.log
```

---

## 5. Penanganan Masalah

### 5.1 Alat konversi Office gagal

Gejala: pesan "mesin konversi tidak tersedia".

Periksa:

```bash
python manage.py periksa_mesin
which libreoffice soffice
```

Bila LibreOffice tidak ada, pasang. Bila ada tetapi tidak terdeteksi, setel `DOKUVIA_LOKASI_LIBREOFFICE` ke jalur lengkap.

Uji manual:

```bash
soffice --headless --convert-to pdf --outdir /tmp dokumen.docx
```

Bila perintah itu gagal, masalahnya pada LibreOffice, bukan pada Dokuvia.

### 5.2 OCR gagal atau menghasilkan teks kosong

Periksa:

```bash
tesseract --list-langs
```

Keluaran harus memuat `ind` dan `eng`. Bila hanya `eng`, data bahasa Indonesia belum terpasang. Lihat [Panduan Instalasi](PANDUAN_INSTALASI.md) bagian prasyarat.

Bila bahasa sudah ada tetapi hasilnya kosong, dokumen mungkin beresolusi terlalu rendah. OCR membutuhkan minimal sekitar 200 DPI untuk hasil yang layak.

### 5.3 Pekerjaan berhenti pada status diproses

Penyebab paling umum: pekerja Celery mati di tengah pemrosesan.

Periksa pekerja:

```bash
celery -A konfigurasi inspect active
celery -A konfigurasi inspect stats
```

Bila tidak ada pekerja yang berjalan, jalankan ulang. Pekerjaan yang tersangkut akan ditandai gagal otomatis setelah 30 menit oleh `tandai_pekerjaan_macet()`, atau segera dengan:

```bash
python manage.py shell -c "from aplikasi.pemrosesan.mesin import tandai_pekerjaan_macet; print(tandai_pekerjaan_macet())"
```

### 5.4 Pembatasan laju memblokir pengguna sah

Gejala: pengguna menerima halaman 429 padahal tidak merasa mengirim banyak permintaan.

Penyebab: pengguna berada di balik NAT bersama banyak orang, sehingga berbagi kuota per alamat IP.

Solusi sementara: naikkan batas melalui variabel lingkungan:

```
DOKUVIA_LAJU_UMUM=600
DOKUVIA_LAJU_UNGGAH=60
```

Solusi jangka panjang: tambahkan pembatasan per akun, bukan hanya per IP.

Bila memakai lebih dari satu proses aplikasi, pastikan `DOKUVIA_GUNAKAN_REDIS_CACHE=true`. Tanpa itu, setiap proses menghitung sendiri, sehingga batas sebenarnya menjadi jumlah proses dikali batas yang dikonfigurasi.

### 5.5 Berkas hasil tidak dapat diunduh

Periksa berurutan:

1. Apakah pekerjaan sudah kedaluwarsa? Lihat `kedaluwarsa_pada`.
2. Apakah berkas fisiknya ada? Bandingkan `jalur_relatif` dengan isi `media/`.
3. Apakah pengguna memakai sesi yang sama? Pekerjaan tamu terikat pada kunci sesi.
4. Apakah direktori `media/` dapat dibaca proses aplikasi? Periksa kepemilikan dan izin.

Bila berkas fisiknya hilang, catatan basis data perlu dibersihkan agar tidak menunjuk berkas yang tidak ada:

```bash
python manage.py bersihkan_pekerjaan --hari 0
```

### 5.6 Lupa sandi tidak mengirim surel

Periksa mode surel:

```bash
python manage.py shell -c "from aplikasi.akun.surel import mode_surel; print(mode_surel())"
```

Hasil `tidak_terkonfigurasi` berarti `DJANGO_EMAIL_HOST` belum terisi. Hasil `konsol` berarti surel hanya dicetak ke log, bukan dikirim. Hasil `smtp` berarti konfigurasi lengkap.

Uji pengiriman:

```bash
python manage.py shell -c "from django.core.mail import send_mail; print(send_mail('Uji', 'Isi uji', None, ['alamat@contoh.id']))"
```

Bila perintah itu gagal, masalahnya pada konfigurasi SMTP, bukan pada Dokuvia. Periksa juga apakah penyedia surel memblokir koneksi dari server Anda.

### 5.7 Ruang disk penuh

Periksa pemakaian:

```bash
du -sh media/ masukan/ keluaran/
find media/ -type f -size +50M -exec ls -lh {} \;
```

Bersihkan pekerjaan lama:

```bash
python manage.py bersihkan_pekerjaan --hari 1
```

Periksa juga direktori sementara sistem. Direktori kerja seharusnya terhapus otomatis, tetapi pemrosesan yang terbunuh paksa dapat meninggalkan sisa:

```bash
ls -d /tmp/dokuvia-* 2>/dev/null | head
```

Sisa yang lebih tua dari satu hari aman dihapus.

### 5.8 Halaman menampilkan galat 500

Pada produksi, pengguna melihat halaman 500 tanpa detail. Detailnya ada pada log.

```bash
tail -100 /var/log/dokuvia/dokuvia.log
```

Untuk menelusuri lebih dalam sementara waktu, jalankan dengan `DJANGO_DEBUG=true` pada lingkungan uji, jangan pada produksi. Mode debug menampilkan jejak tumpukan yang memuat jalur berkas dan potongan kode.

---

## 6. Pemeliharaan Rutin

### Harian

- Periksa `/kesehatan/` melalui pemantauan otomatis.
- Tinjau pekerjaan gagal dalam 24 jam terakhir.

### Mingguan

- Periksa ruang disk.
- Tinjau log untuk galat berulang.
- Periksa apakah ada pekerjaan menumpuk pada status `menunggu`.

### Bulanan

- Perbarui dependensi Python: `pip list --outdated`.
- Tinjau catatan audit untuk pola akses tidak biasa.
- Uji pemulihan cadangan pada lingkungan terpisah.
- Bersihkan catatan audit yang lebih tua dari kebijakan penyimpanan Anda.

### Setiap kali memperbarui kode

```bash
git pull
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
sudo systemctl restart dokuvia
sudo systemctl restart dokuvia-pekerja
```

Selalu cadangkan basis data sebelum menjalankan migrasi.

---

## 7. Cadangan dan Pemulihan

### 7.1 Yang harus dicadangkan

| Komponen | Perintah |
| --- | --- |
| Basis data | `pg_dump -Fc -U dokuvia dokuvia > cadangan.dump` |
| Media | `tar -czf media.tar.gz media/` |
| Berkas `.env` | Salin dengan enkripsi |
| Konfigurasi Nginx | Salin |

Basis data dan media harus dicadangkan pada waktu yang berdekatan. Memulihkan basis data tanpa media menghasilkan catatan tanpa berkas, dan sebaliknya menghasilkan berkas tanpa pemilik.

### 7.2 Memulihkan

```bash
# Basis data
dropdb -U dokuvia dokuvia
createdb -U dokuvia dokuvia
pg_restore -U dokuvia -d dokuvia cadangan.dump

# Media
tar -xzf media.tar.gz
chown -R dokuvia:dokuvia media/
```

Setelah pemulihan, jalankan `python manage.py migrate` untuk memastikan skema sesuai versi kode, lalu periksa `/kesehatan/`.

### 7.3 Menguji pemulihan

Cadangan yang belum pernah diuji bukan cadangan. Lakukan minimal setiap tiga bulan:

1. Siapkan basis data kosong pada server terpisah.
2. Pulihkan cadangan terbaru.
3. Jalankan aplikasi terhadap basis data tersebut.
4. Masuk dengan akun yang diketahui ada.
5. Buka satu pekerjaan lama dan unduh berkasnya.
6. Bandingkan sidik SHA-256 berkas yang diunduh dengan nilai pada basis data.

Bila langkah enam cocok, cadangan Anda benar-benar dapat dipakai.

---

## 8. Keamanan Operasional

**Jangan jalankan dengan `DEBUG=true` pada produksi.** Mode debug membocorkan pengaturan, jalur berkas, dan potongan kode pada halaman galat.

**Jaga `.env`.** Berkas ini memuat kunci rahasia dan sandi SMTP. Izin berkas sebaiknya `600` dan pemiliknya pengguna layanan.

**Batasi akses `/admin/`.** Pertimbangkan untuk membatasinya berdasarkan alamat IP pada Nginx, atau memindahkan jalurnya.

**Periksa header keamanan.** Setelah penyebaran, verifikasi:

```bash
curl -sI https://dokuvia.example.com/ | grep -i "content-security\|strict-transport\|x-content-type\|referrer"
```

**Tinjau catatan audit.** Cari pola percobaan masuk berulang dari satu alamat IP:

```sql
SELECT alamat_ip, COUNT(*) FROM catatan_audit
WHERE jenis_aksi = 'masuk_gagal' AND waktu > now() - interval '24 hours'
GROUP BY alamat_ip HAVING COUNT(*) > 10 ORDER BY COUNT(*) DESC;
```

**Perbarui dependensi.** Kerentanan pada pustaka pengurai PDF adalah risiko nyata karena Dokuvia memproses berkas dari pengguna. Jalankan `pip list --outdated` setiap bulan dan uji pembaruan pada lingkungan terpisah sebelum produksi.

Daftar periksa keamanan lengkap ada pada [Dokumentasi Keamanan](DOKUMENTASI_KEAMANAN.md) bagian 11.

---

## 9. Menyesuaikan Konfigurasi

### 9.1 Pengaturan sistem pada basis data

Tabel `konfigurasi_sistem` menyimpan pengaturan yang dapat diubah tanpa deployment. Setiap baris memiliki `kunci`, `nilai`, `tipe`, `kategori`, dan `keterangan`.

Contoh baris:

| kunci | nilai | tipe | kategori |
| --- | --- | --- | --- |
| `pemeliharaan.pesan` | `Pemeliharaan terjadwal 20 Desember 2026 pukul 22.00 WIB` | teks | umum |
| `unggahan.batas_mb` | `50` | angka | unggahan |
| `surel.aktif` | `true` | boolean | surel |

Nilai pada tabel ini melengkapi, bukan menggantikan, variabel lingkungan. Pengaturan yang menyangkut keamanan proses hanya dapat diubah melalui variabel lingkungan.

### 9.2 Variabel lingkungan yang paling sering diubah

| Variabel | Bawaan | Keterangan |
| --- | --- | --- |
| `DOKUVIA_MODE_ANTREAN` | `sebaris` | `langsung`, `sebaris`, atau `seleri` |
| `DOKUVIA_JUMLAH_PEKERJA_SEBARIS` | `4` | Jumlah thread pada mode sebaris |
| `DOKUVIA_BATAS_UKURAN_BERKAS` | `52428800` | Batas per berkas dalam byte |
| `DOKUVIA_BATAS_JUMLAH_BERKAS` | `30` | Batas jumlah berkas per pekerjaan |
| `DOKUVIA_MASA_SIMPAN_MENIT` | `120` | Masa simpan hasil untuk tamu |
| `DOKUVIA_MASA_SIMPAN_TERDAFTAR_MENIT` | `10080` | Masa simpan hasil untuk pengguna terdaftar |
| `DOKUVIA_BATAS_WAKTU_PEMROSESAN` | `300` | Batas waktu satu pekerjaan dalam detik |
| `DOKUVIA_BAHASA_OCR` | `ind,eng` | Bahasa OCR, dipisah koma |
| `DOKUVIA_DPI_PRATINJAU` | `110` | Resolusi render pratinjau |
| `DOKUVIA_LAJU_UNGGAH` | `30` | Batas unggahan per 60 detik |
| `DOKUVIA_GUNAKAN_REDIS_CACHE` | `false` | Wajib `true` bila ada lebih dari satu proses |

Setelah mengubah variabel lingkungan, jalankan ulang layanan aplikasi dan pekerja.

---

## 10. Bacaan Lanjutan

- [Panduan Deployment](PANDUAN_DEPLOYMENT.md) untuk menyiapkan produksi
- [Dokumentasi Keamanan](DOKUMENTASI_KEAMANAN.md) untuk daftar periksa keamanan
- [Dokumentasi Basis Data](DOKUMENTASI_BASIS_DATA.md) untuk skema dan pemeliharaan tabel
- [Dokumentasi API](DOKUMENTASI_API.md) untuk titik akhir pemantauan
- [Panduan Instalasi](PANDUAN_INSTALASI.md) untuk pemasangan awal
