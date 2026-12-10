# Panduan Instalasi

Dokumen ini menjelaskan cara memasang Dokuvia pada mesin lokal dari awal
sampai aplikasi dapat dibuka di peramban.

## 1. Prasyarat sistem

| Komponen | Versi minimal | Keterangan |
| --- | --- | --- |
| Python | 3.11 | Diuji sampai 3.13 |
| PostgreSQL | 15 | Diuji pada versi 19 |
| Node.js | 20 | Hanya untuk membangun berkas CSS |
| LibreOffice | 7.4 | Untuk konversi Word, Excel, PowerPoint, dan ODF |
| Tesseract OCR | 5.0 | Untuk alat pengenalan karakter |

Tanpa LibreOffice dan Tesseract, aplikasi tetap berjalan, tetapi alat yang
bergantung padanya akan menampilkan pesan galat yang menjelaskan penyebabnya.

## 2. Memasang prasyarat

### Windows

Disarankan memakai pengelola paket Scoop agar perkakas berada pada `PATH`.

```powershell
scoop install python nodejs postgresql
scoop install libreoffice
scoop install tesseract
```

Setelah Tesseract terpasang, unduh data bahasa Indonesia dan Inggris:

```powershell
$tessdata = "$env:USERPROFILE\scoop\apps\tesseract\current\tessdata"
Invoke-WebRequest -Uri "https://github.com/tesseract-ocr/tessdata_fast/raw/main/ind.traineddata" -OutFile "$tessdata\ind.traineddata"
Invoke-WebRequest -Uri "https://github.com/tesseract-ocr/tessdata_fast/raw/main/eng.traineddata" -OutFile "$tessdata\eng.traineddata"
Invoke-WebRequest -Uri "https://github.com/tesseract-ocr/tessdata_fast/raw/main/osd.traineddata" -OutFile "$tessdata\osd.traineddata"
```

Periksa hasilnya:

```powershell
tesseract --list-langs
```

Keluaran yang benar memuat `eng`, `ind`, dan `osd`.

### Ubuntu atau Debian

```bash
sudo apt update
sudo apt install -y python3.12 python3.12-venv python3-pip \
    postgresql postgresql-contrib \
    libreoffice-writer libreoffice-calc libreoffice-impress \
    tesseract-ocr tesseract-ocr-ind tesseract-ocr-eng \
    curl git
```

Pasang Node.js dari NodeSource bila versi pada repositori terlalu lama:

```bash
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
```

### macOS

```bash
brew install python@3.12 node postgresql@16
brew install --cask libreoffice
brew install tesseract tesseract-lang
```

## 3. Menyiapkan basis data

### Membuat basis data dan pengguna

Masuk ke PostgreSQL sebagai pengguna sistem `postgres`:

```bash
sudo -u postgres psql
```

Jalankan perintah berikut di dalam prompt `psql`:

```sql
CREATE USER dokuvia WITH PASSWORD 'ganti-sandi-ini';
CREATE DATABASE dokuvia OWNER dokuvia;
GRANT ALL PRIVILEGES ON DATABASE dokuvia TO dokuvia;
\q
```

Bila akan menjalankan pengujian otomatis, Django membuat basis data terpisah
bernama `uji_dokuvia`. Pengguna basis data harus memiliki hak membuat basis
data:

```sql
ALTER USER dokuvia CREATEDB;
```

## 4. Memasang aplikasi

### Mengambil kode sumber

```bash
git clone https://github.com/hairift/Dokuvia.git
cd Dokuvia
```

### Membuat lingkungan virtual

```bash
python -m venv .venv
```

Aktifkan lingkungan virtual:

```bash
# Linux dan macOS
source .venv/bin/activate

# Windows dengan PowerShell
.venv\Scripts\Activate.ps1

# Windows dengan Git Bash
source .venv/Scripts/activate
```

### Memasang dependensi Python

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

Untuk keperluan pengembangan, pasang juga dependensi tambahan:

```bash
pip install -r requirements-dev.txt
```

### Memasang dependensi CSS

```bash
npm install
npm run css
```

Perintah `npm run css` menghasilkan berkas `aset_statis/css/dokuvia.css`.
Berkas ini tidak disimpan di repositori karena dihasilkan dari
`aset_statis/css/masuk.css`.

Selama pengembangan, jalankan mode pantau pada terminal terpisah agar
perubahan kelas Tailwind langsung terbangun:

```bash
npm run css:awas
```

## 5. Mengatur konfigurasi lingkungan

```bash
cp .env.example .env
```

Buka `.env` lalu sesuaikan nilai berikut:

| Variabel | Wajib diubah | Keterangan |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Ya | Kunci acak panjang, wajib pada produksi |
| `POSTGRES_PASSWORD` | Ya | Harus sama dengan sandi pengguna basis data |
| `POSTGRES_USER` | Ya | Bawaan `dokuvia` |
| `POSTGRES_DB` | Ya | Bawaan `dokuvia` |
| `DOKUVIA_MODE_ANTREAN` | Tidak | Bawaan `sebaris` sudah memadai untuk pengembangan |
| `DOKUVIA_LOKASI_LIBREOFFICE` | Bila perlu | Isi bila `soffice` tidak berada pada `PATH` |

Menghasilkan kunci acak:

```bash
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

## 6. Menyiapkan basis data aplikasi

```bash
python manage.py migrate
```

Perintah ini membuat seluruh tabel. Keluaran yang benar berakhir dengan
baris `Applying ... OK` tanpa galat.

## 7. Memeriksa kesiapan mesin

```bash
python manage.py periksa_mesin
```

Contoh keluaran pada mesin yang lengkap:

```
Kesiapan mesin Dokuvia

  LibreOffice   SIAP   LibreOffice 24.8.4.2
  Tesseract     SIAP   tesseract v5.5.0 (bahasa: eng, ind, osd)
  pypdf         SIAP   7.3.1
  PostgreSQL    SIAP   PostgreSQL 19.0
  Redis         SIAP   tidak diperlukan pada mode sebaris

Seluruh komponen siap dipakai.
```

Bila ada komponen bertanda `BELUM`, alat yang membutuhkannya akan menolak
bekerja dengan pesan yang jelas. Perbaiki komponen tersebut sebelum
melaporkan masalah lain.

## 8. Membuat akun administrator

```bash
python manage.py createsuperuser
```

Isi alamat surel, nama pengguna, dan sandi. Sandi minimal sepuluh karakter
serta tidak boleh memuat kata yang mudah ditebak.

## 9. Menjalankan server pengembangan

```bash
python manage.py runserver
```

Buka <http://127.0.0.1:8000>. Halaman beranda seharusnya tampil lengkap
dengan navigasi, kolom pencarian alat, dan daftar kategori.

Halaman administrasi tersedia pada <http://127.0.0.1:8000/admin/>.

## 10. Mengisi data contoh (opsional)

Untuk meninjau tampilan dasbor, riwayat, dan ruang kerja tanpa mengunggah
dokumen secara manual:

```bash
python manage.py isi_data_contoh
```

Perintah ini membuat pengguna contoh `demo@dokuvia.app` dengan sandi
`DokuviaDemo2026` beserta empat pekerjaan pemrosesan yang sudah selesai.

Untuk menghapus dan membuat ulang:

```bash
python manage.py isi_data_contoh --bersihkan
```

## 11. Menjalankan pengujian

```bash
python manage.py test pengujian --settings=konfigurasi.pengaturan.pengujian
```

Seluruh 191 pengujian seharusnya lulus. Beberapa pengujian dilewati bila
LibreOffice belum terpasang. Rincian pada
[PANDUAN_PENGUJIAN.md](PANDUAN_PENGUJIAN.md).

## 12. Menjalankan pekerja latar (opsional)

Pada mode `sebaris`, pemrosesan berjalan pada thread di dalam proses web
sehingga tidak perlu layanan tambahan. Untuk mode `seleri`, jalankan Redis
lalu pekerja dan penjadwal:

```bash
# Terminal 1
redis-server

# Terminal 2
celery -A konfigurasi worker --loglevel=info --concurrency=2

# Terminal 3
celery -A konfigurasi beat --loglevel=info
```

## Pemecahan masalah

### `ModuleNotFoundError: No module named 'konfigurasi'`

Lingkungan virtual belum aktif, atau perintah dijalankan dari direktori yang
salah. Pastikan Anda berada di direktori yang memuat `manage.py`.

### `django.db.utils.OperationalError: could not connect to server`

PostgreSQL belum berjalan, atau nilai `POSTGRES_*` pada `.env` tidak sesuai.
Periksa dengan:

```bash
psql -h localhost -U dokuvia -d dokuvia -c "select 1"
```

### `psycopg.OperationalError: password authentication failed`

Sandi pada `.env` berbeda dengan sandi pengguna basis data. Ubah sandi
pengguna basis data lalu sesuaikan `.env`:

```sql
ALTER USER dokuvia WITH PASSWORD 'sandi-baru';
```

### Alat konversi Word, Excel, atau PowerPoint gagal

LibreOffice belum terpasang atau tidak ditemukan. Periksa dengan
`python manage.py periksa_mesin`. Bila biner berada di lokasi tidak lazim,
isi `DOKUVIA_LOKASI_LIBREOFFICE` dengan jalur lengkap ke `soffice`.

### Alat OCR gagal dengan pesan data bahasa tidak ditemukan

Data bahasa Tesseract belum diunduh. Ulangi langkah unduh `ind.traineddata`
dan `eng.traineddata`, lalu pastikan `tesseract --list-langs` menampilkan
keduanya.

### Halaman tampil tanpa gaya

Berkas `aset_statis/css/dokuvia.css` belum dibangun. Jalankan `npm run css`.

### Perubahan templat tidak langsung terlihat

Server pengembangan memuat ulang templat pada setiap permintaan. Bila
perubahan tetap tidak terlihat, hentikan server lalu jalankan kembali.
Periksa juga bahwa `DEBUG` bernilai `true` pada modul pengaturan pengembangan.

### Port 8000 sudah dipakai

```bash
python manage.py runserver 8080
```

Atau hentikan proses yang memakai port tersebut:

```bash
# Linux dan macOS
lsof -i :8000

# Windows
netstat -ano | findstr :8000
```

## Langkah berikutnya

- [PANDUAN_PENGEMBANGAN.md](PANDUAN_PENGEMBANGAN.md) untuk mulai mengubah kode.
- [PANDUAN_DEPLOYMENT.md](PANDUAN_DEPLOYMENT.md) untuk menyebarkan ke server.
- [PANDUAN_PENGGUNA.md](PANDUAN_PENGGUNA.md) untuk memahami cara memakai alat.
