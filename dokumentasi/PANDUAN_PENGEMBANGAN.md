# Panduan Pengembangan

Dokumen ini menjelaskan cara bekerja di dalam basis kode Dokuvia: konvensi penamaan, alur menambah alat baru, aturan penulisan kode, dan perkakas yang dipakai sehari-hari.

Panduan ini ditulis untuk pengembang yang sudah menyelesaikan [Panduan Instalasi](PANDUAN_INSTALASI.md) dan memiliki aplikasi berjalan di mesinnya.

---

## 1. Aturan Bahasa

Ini aturan paling penting dan tidak boleh dilanggar.

| Bagian | Bahasa | Contoh |
| --- | --- | --- |
| Nama variabel | Indonesia | `daftar_halaman`, `berkas_masukan`, `jumlah_selesai` |
| Nama fungsi dan metode | Indonesia | `jalankan_pekerjaan()`, `baca_pdf()`, `hitung_ulang()` |
| Nama kelas | Indonesia | `PekerjaanPemrosesan`, `KonteksPemrosesan` |
| Nama tabel basis data | Indonesia | `pekerjaan_pemrosesan`, `berkas_dokumen` |
| Nama kolom basis data | Indonesia | `dibuat_pada`, `nama_asli`, `ukuran_byte` |
| Komentar dan docstring | Indonesia | `"""Mengambil teks dari setiap halaman."""` |
| Pesan galat ke pengguna | Indonesia | `"Berkas tidak dapat dibaca."` |
| Dokumentasi | Indonesia | seluruh berkas di folder ini |
| Nama berkas Python | Indonesia dengan garis bawah | `konversi_masuk.py`, `tanda_tangan.py` |
| Nama templat | Indonesia dengan garis bawah | `daftar.html`, `_status_kartu.html` |
| Nama kelas CSS khusus proyek | Indonesia bila memungkinkan | `.kartu-alat`, `.panel-status` |

Nama pustaka pihak ketiga, nama variabel lingkungan, dan istilah teknis yang tidak punya padanan wajar tetap memakai bentuk aslinya. Contoh: `pypdf`, `PDF`, `OCR`, `DJANGO_SECRET_KEY`, `Celery`.

Hindari tanda pisah panjang (em dash) di seluruh kode, templat, dan dokumentasi. Gunakan titik, koma, titik dua, atau tanda hubung biasa.

---

## 2. Menyiapkan Lingkungan Pengembangan

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows
source .venv/bin/activate     # Linux atau macOS

pip install -r requirements.txt
pip install -r requirements-dev.txt

cp .env.example .env
```

Isi `.env` minimal:

```
DJANGO_SECRET_KEY=ganti-dengan-nilai-acak-panjang
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DOKUVIA_MODE_ANTREAN=sebaris
```

Bangun CSS Tailwind:

```bash
npm install
npm run build:css
```

Jalankan migrasi dan server:

```bash
python manage.py migrate
python manage.py runserver
```

Selama pengembangan aktif, jalankan Tailwind dalam mode pantau pada terminal terpisah:

```bash
npm run watch:css
```

Perintah `npm run` yang tersedia:

| Perintah | Kegunaan |
| --- | --- |
| `npm run build:css` | Membangun CSS Tailwind sekali, terminifikasi untuk produksi |
| `npm run watch:css` | Memantau perubahan templat dan membangun ulang otomatis |
| `npm run build:css:dev` | Membangun CSS tanpa terminifikasi untuk pemeriksaan cepat |

---

## 3. Struktur Berkas yang Sering Disentuh

```
aplikasi/
  pemrosesan/
    registri.py          deklarasi seluruh alat dan parameter
    mesin.py             orkestrasi satu pekerjaan dari awal sampai akhir
    konteks.py           objek KonteksPemrosesan dan GalatPemrosesan
    antrean.py           abstraksi mode antrean (langsung, sebaris, seleri)
    penyimpanan.py       pemindahan berkas dan pembersihan
    layanan/             implementasi setiap alat, dipisah per tema
  alat_pdf/
    katalog.py           deklarasi Alat untuk 82 alat
    views.py             katalog dan halaman detail alat
templat/                 templat Django
aset_statis/             CSS hasil bangun, JavaScript, gambar
pengujian/uji/           berkas uji berawalan uji_
dokumentasi/             dokumen yang sedang Anda baca
```

Penjelasan lebih rinci ada di [Struktur Proyek](STRUKTUR_PROYEK.md).

---

## 4. Alur Menambah Alat Baru

Alat di Dokuvia bersifat deklaratif. Anda tidak menulis formulir, validasi, atau penanganan unggahan secara terpisah. Cukup tiga langkah.

### Langkah 1: tulis fungsi layanan

Buat fungsi di modul yang sesuai di bawah `aplikasi/pemrosesan/layanan/`. Setiap fungsi layanan menerima `KonteksPemrosesan` sebagai argumen pertama.

```python
from __future__ import annotations

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan

def potong_margin(konteks: KonteksPemrosesan) -> None:
    """
    Memangkas margin setiap halaman sesuai nilai pada parameter.

    Parameter:
        konteks: Konteks pemrosesan berisi berkas masukan dan parameter.
    """
    berkas = konteks.berkas_masukan[0]
    atas = int(konteks.parameter.get("atas", 10))
    bawah = int(konteks.parameter.get("bawah", 10))

    pembaca = konteks.buka_pdf(berkas)
    if len(pembaca.pages) == 0:
        raise GalatPemrosesan("Dokumen tidak memiliki halaman.")

    penulis = konteks.penulis_baru()
    for halaman in pembaca.pages:
        kotak = halaman.mediabox
        halaman.mediabox.lower_left = (kotak.left, kotak.bottom + bawah)
        halaman.mediabox.upper_right = (kotak.right, kotak.top - atas)
        penulis.add_page(halaman)

    konteks.simpan_pdf(penulis, "hasil.pdf")
```

Aturan yang wajib dipatuhi:

- Gunakan `konteks.buka_pdf()` dan `konteks.simpan_pdf()`, jangan membuka jalur berkas sendiri. Konteks mengurus direktori kerja sementara dan pembersihannya.
- Naikkan `GalatPemrosesan` dengan pesan berbahasa Indonesia yang bisa dibaca pengguna bila terjadi kondisi yang tidak bisa ditangani. Jangan biarkan pengecualian mentah dari pustaka keluar.
- Jangan menulis ke jaringan, jangan memanggil `subprocess` dengan `shell=True`, dan jangan menyimpan sandi dokumen ke dalam berkas apa pun.
- Bila alat membutuhkan program luar, deklarasikan pada atribut `mesin` (lihat langkah 2) agar pemeriksaan prasyarat berjalan sebelum pemrosesan dimulai.

### Langkah 2: daftarkan alat pada katalog

Buka `aplikasi/alat_pdf/katalog.py` dan tambahkan satu entri `Alat` pada daftar kategori yang sesuai.

```python
Alat(
    kode="potong-margin",
    nama="Potong Margin",
    ringkasan="Pangkas margin atas dan bawah setiap halaman.",
    kategori="atur",
    ikon="crop",
    masukan=("pdf",),
    minimal_berkas=1,
    maksimal_berkas=1,
    parameter=(
        Parameter("atas", "Margin atas", jenis="angka", bawaan=10, satuan="pt", wajib=True, minimum=0),
        Parameter("bawah", "Margin bawah", jenis="angka", bawaan=10, satuan="pt", wajib=True, minimum=0),
    ),
    kata_kunci="margin crop pangkas",
),
```

Kode alat harus unik dan hanya boleh berisi huruf kecil, angka, dan tanda hubung. Kode ini dipakai pada URL, jadi mengubahnya setelah rilis akan memutus tautan yang sudah beredar.

### Langkah 3: hubungkan fungsi dengan kode alat

Tambahkan penanda pada fungsi layanan dari langkah 1.

```python
from aplikasi.pemrosesan.registri import daftarkan_layanan

@daftarkan_layanan("potong-margin")
def potong_margin(konteks: KonteksPemrosesan) -> None:
    ...
```

Setelah ketiga langkah selesai, jalankan pemeriksaan registri:

```bash
python manage.py shell -c "from aplikasi.pemrosesan.registri import periksa_registri; print(periksa_registri())"
```

Fungsi tersebut melaporkan alat yang belum punya layanan dan layanan yang menunjuk kode alat tidak dikenal. Keduanya adalah kesalahan yang harus diperbaiki sebelum melanjutkan.

Alat baru otomatis muncul di katalog, mendapat halaman detail, formulir, validasi, pembatasan laju, dan pencatatan riwayat. Tidak ada langkah tambahan.

---

## 5. Menambah Parameter pada Alat yang Sudah Ada

Tambahkan entri `Parameter` pada tuple `parameter` milik alat tersebut. Jenis yang tersedia:

| Jenis | Kendali yang dirender | Nilai yang diterima layanan |
| --- | --- | --- |
| `teks` | Kotak teks satu baris | `str` |
| `teks_panjang` | Area teks | `str` |
| `angka` | Kotak angka dengan batas minimum dan maksimum | `int` atau `float` |
| `pilihan` | Daftar pilihan | `str` sesuai nilai pilihan |
| `boolean` | Sakelar | `bool` |
| `warna` | Pemilih warna | `str` heksadesimal, misalnya `#ff0000` |
| `rentang` | Dua kotak angka | `str` berformat `1-5` |
| `berkas_gambar` | Unggah berkas gambar tambahan | `BerkasDokumen` |

Atribut `bergantung_pada` membuat parameter hanya aktif bila parameter lain terisi. Ini dipakai misalnya pada posisi tanda air: parameter `posisi_khusus` hanya muncul bila `posisi` disetel ke `khusus`.

Atribut `bantuan` menampilkan keterangan kecil di bawah kendali dan sebaiknya diisi untuk parameter yang maknanya tidak langsung jelas.

Bila parameter berisi rahasia seperti sandi dokumen, namanya wajib mengandung penanda rahasia. Lihat `PENANDA_RAHASIA` pada `aplikasi/pemrosesan/registri.py`. Nilai parameter yang cocok dengan penanda akan dihapus dari basis data setelah pekerjaan selesai dan tidak pernah ditampilkan pada halaman status.

---

## 6. Konvensi Kode Python

Proyek memakai `ruff` dengan konfigurasi pada `pyproject.toml`. Baris dibatasi 100 karakter, dan aturan yang diaktifkan meliputi `E`, `F`, `I` (urutan impor), `UP` (modernisasi sintaks), `B` (jebakan umum), `C4` (pemahaman), `SIM` (penyederhanaan), dan `DJ` (aturan khusus Django).

Jalankan pemeriksaan sebelum melakukan commit:

```bash
ruff check .
ruff format --check .
```

Perbaiki otomatis bila memungkinkan:

```bash
ruff check --fix .
ruff format .
```

Kebiasaan yang dipakai konsisten di seluruh basis kode:

- Selalu sertakan `from __future__ import annotations` di awal modul.
- Gunakan petunjuk tipe pada tanda tangan fungsi, termasuk tipe balikan `-> None`.
- Gunakan `pathlib.Path` untuk operasi jalur, bukan penggabungan string.
- Gunakan `with` untuk setiap pembukaan berkas dan koneksi.
- Tangkap pengecualian spesifik. Bila harus menangkap `Exception`, sertakan komentar `# noqa: BLE001` beserta alasan singkat mengapa penangkapan luas diperlukan.
- Jangan memakai nama variabel satu huruf kecuali pada pemahaman singkat atau indeks perulangan.
- Docstring modul wajib ada dan menjelaskan tujuan modul dalam satu sampai tiga baris.

---

## 7. Konvensi Templat

Templat memakai Django Template Language dengan HTMX untuk pembaruan sebagian dan Alpine.js untuk keadaan antarmuka.

Aturan yang dipakai:

- Setiap templat halaman penuh memperluas `templat/asas.html`.
- Potongan yang dipakai ulang diberi awalan garis bawah, misalnya `_parameter.html`, `_status_kartu.html`.
- Komponen bersama ada di `templat/komponen/`: `navigasi.html`, `kaki.html`, `pesan.html`.
- Semua teks yang dilihat pengguna dibungkus `{% trans %}` atau `{% blocktrans %}` agar dapat diterjemahkan.
- Ikon dirender dengan `data-lucide="nama-ikon"` dan diproses oleh `lucide.min.js`.
- Kelas Tailwind ditulis langsung pada atribut `class`. Tidak ada `@apply` di luar berkas CSS dasar.
- Warna diambil dari variabel CSS kustom yang didefinisikan pada `aset_statis/css/masuk.css`, bukan dari nilai heksadesimal langsung, agar tema terang dan gelap bekerja otomatis.

Karena proyek memakai Alpine.js versi CSP, ekspresi sebaris seperti `x-data="{ buka: false }"` tidak diizinkan. Gunakan `Alpine.data()` yang didaftarkan pada berkas JavaScript terpisah, atau gunakan atribut `x-data` yang menunjuk nama komponen terdaftar.

---

## 8. Menambah Terjemahan

Berkas terjemahan ada di `locale/`. Alur kerjanya:

```bash
python manage.py makemessages -l en
# sunting locale/en/LC_MESSAGES/django.po
python manage.py compilemessages
```

Bahasa Indonesia adalah bahasa sumber. Artinya, teks pada templat dan kode ditulis dalam bahasa Indonesia, lalu diterjemahkan ke bahasa Inggris pada berkas `en`.

Setelah mengubah terjemahan, jalankan ulang server. Berkas `.mo` dibaca saat proses dimulai.

---

## 9. Migrasi Basis Data

Setelah mengubah model:

```bash
python manage.py makemigrations
python manage.py migrate
```

Ketentuan penamaan migrasi: biarkan Django memberi nama otomatis. Jangan memberi nama manual, agar urutan tetap terbaca.

Selalu periksa isi berkas migrasi sebelum menjalankannya, terutama untuk perubahan yang menghapus kolom. Migrasi yang menghapus data tidak dapat dibatalkan.

Nama tabel dan kolom ditetapkan eksplisit melalui `db_table` dan `db_column`. Jangan mengandalkan nama otomatis Django, karena nama otomatis memakai bahasa Inggris dan melanggar aturan bahasa proyek.

---

## 10. Menjalankan Uji

```bash
python manage.py test
```

Penjalan uji khusus proyek mencari berkas dengan pola `uji_*.py`. Rincian lengkap ada di [Panduan Pengujian](PANDUAN_PENGUJIAN.md).

Untuk menjalankan satu modul saja:

```bash
python manage.py test pengujian.uji.uji_alat_atur
```

Untuk satu kelas atau satu metode:

```bash
python manage.py test pengujian.uji.uji_alat_atur.KelasUjiAturHalaman
python manage.py test pengujian.uji.uji_alat_atur.KelasUjiAturHalaman.test_gabung_pdf
```

---

## 11. Pemeriksaan Prasyarat Mesin

Alat yang bergantung pada program luar memerlukan pemeriksaan sebelum dipakai. Jalankan:

```bash
python manage.py periksa_mesin
```

Perintah ini melaporkan ketersediaan LibreOffice, Tesseract, delapan pustaka Python, versi PostgreSQL, dan koneksi Redis. Gunakan laporan ini ketika ada alat yang gagal dengan pesan "mesin tidak tersedia".

---

## 12. Alur Kerja Git

Proyek memakai satu cabang utama bernama `main`. Untuk perubahan:

```bash
git checkout -b fitur/potong-margin
# kerjakan perubahan
ruff check . && ruff format .
python manage.py test
git add -A
git commit -m "Tambah alat potong margin"
git push origin fitur/potong-margin
```

Pesan commit ditulis dalam bahasa Indonesia, memakai bentuk imperatif, dan menjelaskan alasannya bila tidak jelas dari judulnya.

Contoh pesan commit yang baik:

```
Perbaiki lapisan teks PDF tercari yang tidak dapat dicari
Tambah alat potong margin pada kategori atur
Perketat validasi tanda tangan berkas unggahan
Hapus sandi dokumen dari parameter pekerjaan setelah selesai
```

Hindari pesan seperti `update`, `fix`, `wip`, atau `perbaikan kecil`.

---

## 13. Hal yang Sering Salah

**Alat muncul di katalog tetapi selalu gagal.** Periksa apakah fungsi layanan sudah memakai penanda `@daftarkan_layanan` dengan kode yang tepat. Jalankan `periksa_registri()`.

**Perubahan CSS tidak muncul.** Tailwind membangun CSS dari pemindaian templat. Jalankan ulang `npm run build:css`. Pada mode pengembangan, pastikan `npm run watch:css` berjalan.

**Tema gelap tidak berpengaruh.** Warna harus diambil dari variabel CSS. Nilai heksadesimal langsung akan tetap sama pada kedua tema.

**Uji tidak ditemukan.** Nama berkas harus berawalan `uji_` dan nama kelas harus berawalan `KelasUji`. Berkas bernama `test_sesuatu.py` tidak akan dijalankan.

**Tombol mata pada kolom sandi tidak berfungsi.** Periksa bahwa kolom tersebut memakai `x-data` komponen yang terdaftar pada `aset_statis/js/`, bukan ekspresi sebaris. Build Alpine CSP menolak ekspresi sebaris.

**Pemrosesan berjalan lama lalu gagal tanpa pesan.** Periksa batas waktu `DOKUVIA_BATAS_WAKTU_PEMROSESAN`. Nilai bawaan 300 detik. Untuk dokumen sangat besar, naikkan nilai tersebut dan sesuaikan `CELERY_TASK_TIME_LIMIT` yang diturunkan darinya.

---

## 14. Bacaan Lanjutan

- [Arsitektur Sistem](ARSITEKTUR_SISTEM.md) untuk gambaran aliran data dari unggahan sampai unduhan
- [Dokumentasi Basis Data](DOKUMENTASI_BASIS_DATA.md) untuk skema tabel
- [Dokumentasi Keamanan](DOKUMENTASI_KEAMANAN.md) untuk keputusan keamanan dan alasannya
- [Panduan Pengujian](PANDUAN_PENGUJIAN.md) untuk cara menulis uji yang memeriksa isi dokumen
- [Panduan Kontribusi](PANDUAN_KONTRIBUSI.md) untuk aturan pengiriman perubahan
