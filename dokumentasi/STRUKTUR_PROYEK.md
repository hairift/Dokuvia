# Struktur Proyek

Dokumen ini memetakan setiap direktori dan berkas penting pada Dokuvia, beserta alasan keberadaannya.

---

## 1. Pohon Direktori Tingkat Atas

```
Dokuvia/
├── aplikasi/            kode Python aplikasi, dipecah per domain
├── aset_statis/         sumber CSS, JavaScript, gambar, manifest
├── aset_terkumpul/      hasil collectstatic, dibuat saat deployment
├── deployment/          skrip masuk dan konfigurasi Nginx
├── dokumentasi/         dokumen berbahasa Indonesia
├── konfigurasi/         pengaturan Django, URL utama, WSGI, ASGI, Celery
├── locale/              berkas terjemahan
├── media/               berkas unggahan dan hasil pemrosesan
├── pengujian/           penjalan uji khusus dan seluruh berkas uji
├── templat/             templat Django
├── .env.example         contoh variabel lingkungan
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── LICENSE              GNU AGPL-3.0 lengkap
├── README.md
├── manage.py
├── package.json
├── pyproject.toml       metadata proyek dan konfigurasi ruff serta pytest
├── requirements.txt
├── requirements-dev.txt
└── tailwind.config.js
```

Direktori `node_modules/`, `.venv/`, `aset_terkumpul/`, `media/`, dan `__pycache__/` tidak masuk ke repositori. Daftar lengkap ada pada `.gitignore`.

---

## 2. Direktori `aplikasi/`

Berisi sebelas aplikasi Django. Setiap aplikasi memiliki `apps.py` dan, bila memiliki model, sebuah direktori `migrations/`.

```
aplikasi/
├── inti/           halaman publik, audit, konfigurasi sistem, middleware
├── akun/           pengguna, autentikasi, pengaturan akun
├── alat_pdf/       katalog alat dan halaman detail alat
├── pemrosesan/     registri, mesin, antrean, layanan, status pekerjaan
├── pembaca_pdf/    pembaca dokumen
├── penyunting_pdf/ penyunting ringan
├── ruang_kerja/    koleksi dokumen tersimpan
├── riwayat/        riwayat pekerjaan dan aktivitas
├── notifikasi/     pemberitahuan dalam aplikasi
└── dasbor/         ringkasan dan statistik pengguna
```

### 2.1 `aplikasi/inti/`

| Berkas | Isi |
| --- | --- |
| `views.py` | Beranda publik, Tentang, Privasi, Lisensi, indeks dokumentasi, detail dokumentasi, sitemap, robots, pemeriksaan kesehatan, penangan 403/404/429/500, pengalih tema dan bahasa |
| `models.py` | `KonfigurasiSistem` dan `CatatanAudit` |
| `middleware.py` | `PenjagaSesiTamu`, `PembatasLajuPermintaan`, `KebijakanKeamananKonten` |
| `konteks.py` | Penyusun konteks templat global: nama situs, versi, navigasi, notifikasi belum dibaca |
| `templatetag.py` | Penyaring dan tag khusus seperti pemformatan ukuran byte dan waktu relatif |
| `sitemap.py` | `SitemapStatis` untuk halaman publik |
| `urls.py` | Beranda, pengalih tema, pengalih bahasa, kesehatan ringkas |
| `management/commands/isi_data_contoh.py` | Pengisi data contoh beserta akun demo dan empat pekerjaan nyata |

### 2.2 `aplikasi/akun/`

| Berkas | Isi |
| --- | --- |
| `models.py` | `Pengguna` kustom, `ProfilPengguna`, `TokenAturUlangSandi`, `TokenVerifikasiSurel`, `SesiPengguna` |
| `backend.py` | `BackendSurelAtauNamaPengguna`, menerima surel maupun nama pengguna |
| `forms.py` | Formulir masuk, daftar, lupa sandi, atur ulang sandi, pengaturan profil dan sandi |
| `validator.py` | `ValidatorKekuatanSandi` dengan daftar kata terlarang berbahasa Indonesia |
| `surel.py` | Penyusun dan pengirim surel atur ulang sandi serta verifikasi |
| `views.py` | Seluruh tampilan autentikasi dan pengaturan akun |
| `admin.py` | Pendaftaran model pengguna pada panel admin |

### 2.3 `aplikasi/alat_pdf/`

| Berkas | Isi |
| --- | --- |
| `katalog.py` | Deklarasi `Alat` untuk seluruh 82 alat, dikelompokkan per kategori |
| `views.py` | `katalog()` dengan pencarian dan penyaringan, `detail_alat()` dengan penanganan unggahan |
| `models.py` | `KonfigurasiAlat`, dipakai untuk menonaktifkan alat atau mengubah batasnya tanpa mengubah kode |
| `urls.py` | `/alat/` dan `/alat/<kode>/` |

Berkas `katalog.py` adalah tempat paling sering disentuh ketika menambah alat. Berkas ini sengaja hanya berisi data, bukan logika.

### 2.4 `aplikasi/pemrosesan/`

Ini inti sistem.

| Berkas | Isi |
| --- | --- |
| `registri.py` | `Alat`, `Parameter`, `JENIS_MASUKAN`, `JENIS_PARAMETER`, `daftarkan_alat()`, `daftarkan_layanan()`, `periksa_registri()`, `periksa_kelengkapan()`, penanda rahasia |
| `mesin.py` | `jalankan_pekerjaan()`, `_eksekusi()`, `_simpan_keluaran()`, `tandai_pekerjaan_macet()`, pembersihan parameter rahasia |
| `konteks.py` | `KonteksPemrosesan`, `Keluaran`, `GalatPemrosesan` |
| `antrean.py` | `kirim_ke_antrean()` dengan tiga mode |
| `penyimpanan.py` | Pemindahan dan penghapusan berkas pekerjaan |
| `akses.py` | Pemeriksaan kepemilikan pekerjaan untuk pengguna dan tamu |
| `models.py` | `PekerjaanPemrosesan`, `BerkasDokumen`, `StatusPekerjaan`, `PeranBerkas` |
| `tugas.py` | Tugas Celery: menjalankan pekerjaan, membersihkan dokumen kedaluwarsa, menandai pekerjaan macet |
| `views.py` | Halaman status, status sebagian, status JSON, unduhan, hapus, batal |
| `management/commands/bersihkan_pekerjaan.py` | Pembersihan manual dengan opsi `--dry-run` dan `--hari` |
| `management/commands/periksa_mesin.py` | Laporan ketersediaan program luar dan pustaka |

#### Direktori `layanan/`

Implementasi setiap alat, dipisah menurut tema agar tidak ada berkas raksasa.

| Berkas | Alat yang diimplementasikan |
| --- | --- |
| `dasar.py` | Fungsi bersama: buka PDF, verifikasi, sidik SHA-256, nama berkas aman, potongan teks per posisi |
| `halaman.py` | Empat belas alat kategori Atur Halaman |
| `konversi_masuk.py` | Konversi ke PDF: Word, Excel, PowerPoint, ODF, HTML, teks, gambar |
| `konversi_keluar.py` | Konversi dari PDF: Word, Excel, PowerPoint, teks, Markdown, HTML, JSON, PNG, JPG, PDF/A |
| `tata_letak.py` | Nomor halaman, header dan footer, watermark, orientasi, ukuran halaman |
| `anotasi.py` | Sorot, garis bawah, coret, catatan lengket, komentar, hapus dan ratakan anotasi |
| `hias.py` | Tambah teks, gambar, bentuk, tautan, gambar bebas |
| `formulir.py` | Buat kolom formulir dan isi formulir |
| `metadata.py` | Sunting, ekstrak, inspektur, dan hapus metadata |
| `optimasi.py` | Kompres, kurangi resolusi, optimasi gambar, perbaiki, ratakan |
| `keamanan.py` | Kunci, buka kunci, enkripsi, atur izin, verifikasi integritas |
| `redaksi.py` | Redaksi permanen |
| `tanda_tangan.py` | Tanda tangan digital PAdES dan verifikasi tanda tangan |
| `ocr.py` | OCR PDF, PDF tercari, PDF ke JSON dan Markdown melalui OCR |
| `ekstraksi.py` | Ekstrak teks, tabel, gambar, lampiran, teks per halaman |
| `bandingkan.py` | Perbandingan teks antara dua dokumen |

### 2.5 Aplikasi lain

| Aplikasi | Berkas penting |
| --- | --- |
| `pembaca_pdf` | `views.py` dengan `baca()`, `gambar_halaman()`, `teks_dokumen()`, `info_dokumen()` |
| `penyunting_pdf` | `layanan.py` untuk menerapkan suntingan, `views.py` untuk antarmuka |
| `ruang_kerja` | `models.py` dengan `DokumenRuangKerja`, `views.py` untuk daftar, simpan, buka, hapus, favorit |
| `riwayat` | `models.py` dengan `RiwayatAktivitas`, `views.py` untuk daftar pekerjaan dan aktivitas |
| `notifikasi` | `models.py` dengan `Notifikasi`, `konteks.py` untuk jumlah belum dibaca |
| `dasbor` | `views.py` dengan `beranda()` dan `statistik()` |

---

## 3. Direktori `konfigurasi/`

```
konfigurasi/
├── __init__.py            memuat aplikasi Celery bila tersedia
├── lingkungan.py          pembaca variabel lingkungan bertipe
├── celery.py              aplikasi Celery dan tugas pemeriksaan koneksi
├── urls.py                URL utama proyek
├── wsgi.py                titik masuk WSGI
├── asgi.py                titik masuk ASGI
└── pengaturan/
    ├── basis.py           pengaturan bersama untuk semua lingkungan
    ├── pengembangan.py    DEBUG aktif, surel ke konsol
    ├── pengujian.py       basis data uji, antrean langsung, pembatas laju mati
    └── produksi.py        HTTPS wajib, HSTS, cookie aman, surel SMTP
```

`lingkungan.py` menyediakan pembaca `teks()`, `angka()`, `boolean()`, dan `daftar()` yang membaca dari variabel lingkungan dengan nilai bawaan bertipe benar. Semua pengaturan yang dapat diubah saat deployment melewati modul ini, sehingga tidak ada nilai yang perlu disunting langsung pada berkas Python.

Modul pengaturan dipilih melalui `DJANGO_SETTINGS_MODULE`. Berkas `manage.py` memakai `pengembangan` secara bawaan.

---

## 4. Direktori `templat/`

```
templat/
├── asas.html              templat induk untuk semua halaman penuh
├── komponen/
│   ├── navigasi.html      bilah atas dengan menu, tema, bahasa, akun
│   ├── kaki.html          kaki halaman
│   └── pesan.html         penampil pesan sistem
├── inti/                  beranda, tentang, privasi, lisensi, dokumentasi
├── akun/                  masuk, daftar, lupa sandi, pengaturan
├── alat/                  katalog, detail, _parameter
├── pemrosesan/            status, _status_kartu
├── pembaca/               baca
├── penyunting/            sunting
├── riwayat/               daftar, aktivitas
├── ruang_kerja/           daftar
├── dasbor/                beranda
├── surel/                 templat surel HTML dan teks biasa
└── kesalahan/             403, 404, 429, 500
```

Berkas berawalan garis bawah adalah potongan yang disertakan ke templat lain, bukan halaman utuh. Berkas `templat/alat/_parameter.html` merender satu kendali formulir berdasarkan jenis parameter, dan dipakai bersama oleh seluruh 82 alat.

Templat surel tersedia dalam dua bentuk: `.html` untuk klien surel modern dan `.txt` untuk klien yang hanya menerima teks biasa.

---

## 5. Direktori `aset_statis/`

```
aset_statis/
├── css/
│   ├── masuk.css          CSS sumber dengan variabel dan direktif Tailwind
│   └── dokuvia.css        hasil bangun Tailwind, dipakai halaman
├── js/
│   ├── dokuvia.js         perilaku umum: menu, tema, pembatas laju klien
│   ├── komponen.js        komponen Alpine terdaftar
│   ├── tema.js            penerapan tema sebelum halaman dirender
│   ├── pembaca.js         pembaca dokumen
│   ├── penyunting.js      penyunting dokumen
│   ├── kanvas.js          penggambar kotak pada pratinjau halaman
│   └── pustaka/
│       ├── htmx.min.js        2.0.4
│       ├── alpine-csp.min.js  3.14.8 build CSP
│       ├── alpine.min.js      cadangan build standar
│       └── lucide.min.js      0.469.0
├── gambar/
│   ├── logo-dokuvia.svg           logo utama
│   ├── logo-dokuvia-gelap.svg     logo untuk tema gelap
│   ├── favicon.svg
│   ├── logo-192.png               ikon PWA
│   ├── logo-512.png
│   ├── logo-maskable-512.png
│   └── apple-touch-icon.png
└── manifest.webmanifest   manifest aplikasi web progresif
```

Pustaka JavaScript disimpan lokal, bukan diambil dari CDN. Alasannya dua: kebijakan keamanan konten yang ketat hanya mengizinkan skrip dari asal yang sama, dan aplikasi tetap berfungsi tanpa akses internet.

---

## 6. Direktori `pengujian/`

```
pengujian/
├── penjalan.py            PenjalanUji, mencari berkas uji_*.py
├── berkas/
│   └── pembuat.py         pembuat berkas uji: PDF, PNG, JPG, TXT, HTML, DOCX, XLSX, PPTX, ZIP, P12
└── uji/
    ├── alat_bantu.py      jalankan_alat() dan pembaca hasil
    ├── uji_registri.py            15 uji
    ├── uji_alat_atur.py           16 uji
    ├── uji_alat_konversi.py       23 uji
    ├── uji_alat_sunting.py        19 uji
    ├── uji_alat_optimasi.py        8 uji
    ├── uji_alat_keamanan.py       16 uji
    ├── uji_alat_ocr.py            15 uji
    ├── uji_alat_lanjutan.py        8 uji
    ├── uji_akun.py                20 uji
    ├── uji_keamanan_situs.py      19 uji
    ├── uji_halaman.py             19 uji
    └── uji_pembaca_penyunting.py  13 uji
```

Jumlah seluruhnya 191 uji. Berkas `penjalan.py` diperlukan karena penjalan bawaan Django hanya mencari berkas berawalan `test`, sedangkan konvensi bahasa proyek memakai awalan `uji`.

---

## 7. Direktori `dokumentasi/`

Berisi tujuh belas berkas Markdown yang juga dapat dibaca langsung dari aplikasi pada `/dokumentasi/`. Nama berkas harus sama persis dengan kunci pada `DOKUMEN_PUBLIK` di `aplikasi/inti/views.py`, karena tampilan menerjemahkan slug URL menjadi nama berkas.

Direktori `dokumentasi/gambar/` menyimpan tangkapan layar yang dipakai pada dokumentasi.

---

## 8. Direktori `deployment/`

| Berkas | Isi |
| --- | --- |
| `masuk.sh` | Skrip masuk kontainer: menunggu PostgreSQL siap, menjalankan migrasi, mengumpulkan aset statis, lalu menjalankan perintah yang diberikan |
| `nginx-dokuvia.conf` | Konfigurasi Nginx: batas unggahan 220 MB, pembatasan laju, penyajian aset statis dan media, penyembunyian versi server |
| `proksi-umum.conf` | Header proksi bersama dan batas waktu baca 330 detik |

---

## 9. Berkas Tingkat Atas

| Berkas | Kegunaan |
| --- | --- |
| `manage.py` | Titik masuk perintah Django |
| `requirements.txt` | Dependensi runtime dengan versi terkunci |
| `requirements-dev.txt` | Perkakas pengembangan: ruff, coverage, pytest, pytest-django |
| `pyproject.toml` | Metadata proyek, konfigurasi ruff, konfigurasi pytest |
| `package.json` | Perintah bangun CSS Tailwind |
| `tailwind.config.js` | Pemindaian templat, warna dari variabel CSS, plugin formulir |
| `Dockerfile` | Bangun dua tahap: CSS pada Node, runtime pada Python dengan LibreOffice dan Tesseract |
| `docker-compose.yml` | Enam layanan: basis data, Redis, aplikasi, pekerja, penjadwal, Nginx |
| `.env.example` | Daftar lengkap variabel lingkungan yang dibaca pengaturan |
| `LICENSE` | Teks lengkap GNU AGPL-3.0 dengan tajuk hak cipta |
| `README.md` | Ikhtisar proyek untuk halaman repositori |

---

## 10. Berkas yang Tidak Boleh Masuk Repositori

`.gitignore` mengecualikan:

- `.env` dan seluruh variannya, karena berisi kunci rahasia
- `media/` dan `media_uji/`, karena berisi dokumen pengguna
- `aset_terkumpul/`, karena hasil bangun
- `node_modules/` dan `.venv/`
- `__pycache__/`, `*.pyc`, `.pytest_cache/`, `.ruff_cache/`
- berkas basis data SQLite lokal
- berkas log dan berkas sementara

Bila sebuah dokumen uji tidak sengaja ter-commit, riwayat Git harus dibersihkan, bukan hanya berkasnya dihapus pada commit berikutnya.

---

## 11. Bacaan Lanjutan

- [Arsitektur Sistem](ARSITEKTUR_SISTEM.md) untuk alasan di balik pembagian ini
- [Panduan Pengembangan](PANDUAN_PENGEMBANGAN.md) untuk alur menambah alat
- [Dokumentasi Basis Data](DOKUMENTASI_BASIS_DATA.md) untuk skema tabel
