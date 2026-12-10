<div align="center">

<img src="aset_statis/gambar/logo-dokuvia.svg" alt="Logo Dokuvia" width="96" height="96">

# Dokuvia

**Every Document. One Workspace.**

Ruang kerja dokumen terpadu untuk mengatur halaman, mengonversi format,
menyunting, mengompres, mengamankan, dan mengenali teks dokumen PDF.
Dibangun dengan Django, PostgreSQL, HTMX, Alpine.js, dan Tailwind CSS.

[![Lisensi: AGPL v3](https://img.shields.io/badge/lisensi-AGPL--3.0-3B82F6.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-3776AB.svg)](https://www.python.org/)
[![Django](https://img.shields.io/badge/django-5.2-0C4B33.svg)](https://www.djangoproject.com/)
[![PostgreSQL](https://img.shields.io/badge/postgresql-15%2B-4169E1.svg)](https://www.postgresql.org/)
[![Status](https://img.shields.io/badge/status-1.0.0-8B5CF6.svg)](dokumentasi/CHANGELOG.md)

[Fitur](#fitur) | [Instalasi cepat](#instalasi-cepat) | [Dokumentasi](#dokumentasi) | [Lisensi](#lisensi)

</div>

---

## Tentang

Dokuvia adalah platform pengelolaan PDF sumber terbuka yang menyatukan
**82 alat** dalam satu ruang kerja. Alih-alih berpindah antar layanan daring
yang berbeda untuk setiap tugas, seluruh pekerjaan dokumen dapat diselesaikan
di satu tempat dengan antarmuka yang konsisten.

Dokumen diproses di server yang Anda kendalikan sendiri. Tidak ada berkas
yang dikirim ke pihak ketiga, dan tidak ada pelacakan iklan.

## Fitur

Tujuh kategori alat, semuanya berfungsi penuh dan teruji otomatis:

| Kategori | Jumlah | Contoh alat |
| --- | --- | --- |
| Atur Halaman | 14 | Gabung PDF, pisah PDF, putar halaman, susun ulang halaman |
| Konversi | 19 | PDF ke Word, Excel ke PDF, gambar ke PDF, HTML ke PDF |
| Sunting dan Anotasi | 18 | Tambah teks, watermark, nomor halaman, sorot teks, formulir |
| Kompresi dan Optimasi | 6 | Kompres PDF, hapus metadata, ratakan PDF |
| Keamanan Dokumen | 9 | Kunci PDF, redaksi permanen, tanda tangan digital PAdES |
| OCR dan Kecerdasan Dokumen | 9 | OCR PDF, PDF tercari, ekstrak tabel, ekstrak gambar |
| Alat Lanjutan | 7 | Inspektur metadata, pratinjau halaman, validasi PDF/A |

Kemampuan pendukung:

- **Pembaca PDF bawaan** dengan perbesaran dan pencarian teks di seluruh dokumen.
- **Penyunting visual** untuk menambah teks, bentuk, dan coretan langsung pada halaman.
- **Mode tamu** sehingga pengguna dapat mencoba tanpa membuat akun.
- **Ruang kerja** untuk menyimpan dokumen yang sering dipakai.
- **Antarmuka dua bahasa** Indonesia dan Inggris, dengan tema terang, gelap, dan mengikuti sistem.
- **Pemrosesan latar** memakai Celery dan Redis untuk pekerjaan berukuran besar.

## Tumpukan teknologi

| Lapisan | Teknologi |
| --- | --- |
| Bahasa | Python 3.11 sampai 3.13 |
| Kerangka web | Django 5.2 |
| Basis data | PostgreSQL 15 atau lebih baru |
| Antarmuka | Django Templates, HTMX 2, Alpine.js 3 (CSP), Tailwind CSS 3 |
| Ikon | Lucide |
| Mesin PDF | pypdf, pypdfium2, reportlab |
| Konversi kantor | LibreOffice |
| Pengenalan karakter | Tesseract OCR |
| Tanda tangan digital | pyHanko dengan PAdES |
| Antrean | Celery dan Redis |
| Penyajian | Gunicorn, WhiteNoise, Nginx |
| Kontainer | Docker dan Docker Compose |

## Instalasi cepat

### Prasyarat

- Python 3.11 atau lebih baru
- PostgreSQL 15 atau lebih baru
- Node.js 20 atau lebih baru, hanya untuk membangun CSS
- LibreOffice, untuk alat konversi dokumen kantor
- Tesseract OCR beserta data bahasa Indonesia dan Inggris

### Langkah

```bash
# 1. Siapkan lingkungan virtual
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Pasang dependensi Python
pip install -r requirements.txt

# 3. Pasang dependensi CSS dan bangun berkas gaya
npm install
npm run css

# 4. Siapkan konfigurasi lingkungan
cp .env.example .env
# Sesuaikan nilai POSTGRES_* dan DJANGO_SECRET_KEY

# 5. Siapkan basis data
createdb dokuvia
python manage.py migrate

# 6. Buat akun administrator
python manage.py createsuperuser

# 7. Jalankan server pengembangan
python manage.py runserver
```

Buka <http://127.0.0.1:8000> pada peramban.

Panduan lengkap tersedia pada [PANDUAN_INSTALASI.md](dokumentasi/PANDUAN_INSTALASI.md).

### Menjalankan dengan Docker

```bash
cp .env.example .env
# Sesuaikan POSTGRES_PASSWORD dan DJANGO_SECRET_KEY pada .env

docker compose up --build -d
docker compose exec aplikasi python manage.py createsuperuser
```

Aplikasi tersedia pada <http://localhost>.

## Tangkapan layar

Seluruh gambar di bawah diambil dari aplikasi yang benar-benar berjalan pada
peramban sungguhan, bukan gambar hasil rekayasa.

| Beranda | Katalog alat |
| --- | --- |
| ![Beranda Dokuvia](dokumentasi/gambar/beranda.png) | ![Katalog alat Dokuvia](dokumentasi/gambar/katalog-alat.png) |

| Dasbor pengguna | Pembaca PDF |
| --- | --- |
| ![Dasbor Dokuvia](dokumentasi/gambar/dasbor.png) | ![Pembaca PDF Dokuvia](dokumentasi/gambar/pembaca-pdf.png) |

Tangkapan lain tersedia pada direktori [`dokumentasi/gambar/`](dokumentasi/gambar/):
halaman masuk, daftar, detail alat, status pekerjaan, penyunting PDF, riwayat,
ruang kerja, dokumentasi, halaman Tentang, halaman Privasi, pengaturan profil,
serta beranda dengan tema gelap.

## Pengujian

Dokuvia memiliki **191 pengujian otomatis** yang membuka kembali setiap
dokumen hasil untuk memastikan isinya benar, bukan hanya memeriksa kode status.

```bash
python manage.py test
```

Ringkasan cakupan:

| Kelompok | Isi |
| --- | --- |
| Integritas registri | Kelengkapan alat, kategori, dan parameter |
| Alat pemrosesan | Setiap kategori alat, hasil dibuka kembali dan diperiksa |
| Autentikasi | Pendaftaran, masuk, keluar, lupa sandi, ubah sandi |
| Keamanan | Isolasi kepemilikan, CSRF, pembatas laju, kerahasiaan sandi |
| Halaman | Seluruh rute publik dan terbatas |
| Pembaca dan penyunting | Titik akhir gambar halaman, pencarian, penerapan suntingan |

Lihat [PANDUAN_PENGUJIAN.md](dokumentasi/PANDUAN_PENGUJIAN.md) untuk rincian.

## Dokumentasi

Seluruh dokumentasi ditulis dalam bahasa Indonesia dan tersedia pada direktori
[`dokumentasi/`](dokumentasi/):

| Berkas | Isi |
| --- | --- |
| [README.md](dokumentasi/README.md) | Indeks dokumentasi dan urutan membacanya |
| [PANDUAN_INSTALASI.md](dokumentasi/PANDUAN_INSTALASI.md) | Pemasangan pada mesin lokal dan server |
| [PANDUAN_PENGEMBANGAN.md](dokumentasi/PANDUAN_PENGEMBANGAN.md) | Alur kerja pengembang dan konvensi kode |
| [ARSITEKTUR_SISTEM.md](dokumentasi/ARSITEKTUR_SISTEM.md) | Rancangan lapisan dan aliran data |
| [STRUKTUR_PROYEK.md](dokumentasi/STRUKTUR_PROYEK.md) | Penjelasan setiap direktori dan berkas |
| [DOKUMENTASI_BASIS_DATA.md](dokumentasi/DOKUMENTASI_BASIS_DATA.md) | Skema tabel dan relasi |
| [DOKUMENTASI_API.md](dokumentasi/DOKUMENTASI_API.md) | Titik akhir JSON dan HTMX |
| [DOKUMENTASI_KEAMANAN.md](dokumentasi/DOKUMENTASI_KEAMANAN.md) | Kendali keamanan yang diterapkan |
| [KEBIJAKAN_PRIVASI.md](dokumentasi/KEBIJAKAN_PRIVASI.md) | Data yang diproses dan masa simpannya |
| [PANDUAN_PENGGUNA.md](dokumentasi/PANDUAN_PENGGUNA.md) | Cara memakai setiap kategori alat |
| [PANDUAN_ADMINISTRATOR.md](dokumentasi/PANDUAN_ADMINISTRATOR.md) | Pengelolaan panel administrasi |
| [PANDUAN_DEPLOYMENT.md](dokumentasi/PANDUAN_DEPLOYMENT.md) | Penyebaran ke server produksi |
| [PANDUAN_PENGUJIAN.md](dokumentasi/PANDUAN_PENGUJIAN.md) | Menjalankan dan menambah pengujian |
| [PANDUAN_KONTRIBUSI.md](dokumentasi/PANDUAN_KONTRIBUSI.md) | Aturan kontribusi dan gaya kode |
| [DAFTAR_FITUR.md](dokumentasi/DAFTAR_FITUR.md) | Rincian seluruh 82 alat |
| [CHANGELOG.md](dokumentasi/CHANGELOG.md) | Riwayat perubahan versi |
| [MATRIKS_KELENGKAPAN_FITUR.md](dokumentasi/MATRIKS_KELENGKAPAN_FITUR.md) | Status jujur setiap fitur |

## Keamanan

Dokuvia menerapkan pertahanan berlapis:

- Perlindungan CSRF pada seluruh permintaan yang mengubah data.
- Kebijakan keamanan konten yang membatasi seluruh sumber daya pada asal yang sama.
- Validasi tanda tangan biner berkas, bukan hanya ekstensi.
- Isolasi kepemilikan dokumen antara pengguna dan antar sesi tamu.
- Pembatasan laju permintaan pada unggahan, masuk, dan pendaftaran.
- Sandi dokumen hanya dipakai selama pemrosesan lalu dihapus dari basis data.
- Eksekusi perkakas eksternal tanpa shell dan dengan batas waktu.

Menemukan masalah keamanan? Lihat [DOKUMENTASI_KEAMANAN.md](dokumentasi/DOKUMENTASI_KEAMANAN.md).

## Lisensi

Hak cipta (C) 2026 Muhammad Arif Triyana.

Dokuvia adalah perangkat lunak bebas: Anda dapat menyebarkan ulang dan
mengubahnya di bawah ketentuan **GNU Affero General Public License** sebagaimana
diterbitkan oleh Free Software Foundation, baik versi 3 Lisensi maupun versi
yang lebih baru.

Perangkat lunak ini disebarkan dengan harapan bermanfaat, tetapi **TANPA JAMINAN
APA PUN**, termasuk jaminan kelayakan untuk diperdagangkan atau kesesuaian untuk
tujuan tertentu.

Karena Dokuvia menggunakan AGPL-3.0, siapa pun yang menjalankan versi modifikasi
sebagai layanan jaringan wajib menyediakan kode sumbernya kepada pengguna layanan
tersebut. Teks lengkap lisensi tersedia pada berkas [LICENSE](LICENSE).

## Penghargaan

Dokuvia berdiri di atas kerja keras komunitas sumber terbuka:
Django, pypdf, pypdfium2, reportlab, Pillow, pyHanko, LibreOffice, Tesseract,
HTMX, Alpine.js, Tailwind CSS, dan Lucide.

---

<div align="center">

Dibuat dengan teliti di Indonesia.

**Dokuvia** - Every Document. One Workspace.

</div>
