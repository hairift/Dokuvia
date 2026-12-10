# Panduan Kontribusi

Terima kasih atas minat Anda pada Dokuvia. Dokumen ini menjelaskan cara mengirimkan perubahan agar dapat ditinjau dan diterima dengan lancar.

---

## 1. Sebelum Memulai

**Baca dokumen ini sampai selesai.** Sebagian besar kontribusi yang ditolak bukan karena kualitas kodenya, melainkan karena tidak mengikuti konvensi yang berlaku.

**Periksa issue yang sudah ada.** Mungkin masalah yang Anda temui sudah dilaporkan, atau fitur yang Anda rencanakan sudah dalam pengerjaan.

**Buka issue sebelum menulis kode** untuk perubahan yang berskala besar. Ini mencegah Anda menghabiskan waktu pada sesuatu yang tidak sesuai arah proyek. Perbaikan bug kecil dan perbaikan dokumentasi tidak memerlukan issue lebih dulu.

**Untuk laporan keamanan, jangan buka issue publik.** Hubungi pemelihara secara langsung. Lihat [Dokumentasi Keamanan](DOKUMENTASI_KEAMANAN.md) bagian 12.

---

## 2. Aturan Bahasa

Ini aturan yang paling sering dilanggar oleh kontributor baru, dan pelanggarannya menyebabkan perubahan ditolak meskipun kodenya benar.

Seluruh kode ditulis dalam bahasa Indonesia:

- Nama variabel: `daftar_halaman`, `berkas_masukan`, `jumlah_selesai`
- Nama fungsi: `jalankan_pekerjaan()`, `baca_pdf()`, `hitung_ulang()`
- Nama kelas: `PekerjaanPemrosesan`, `KonteksPemrosesan`
- Nama tabel dan kolom basis data: `pekerjaan_pemrosesan`, `dibuat_pada`
- Komentar dan docstring
- Pesan galat yang dilihat pengguna
- Dokumentasi
- Nama berkas Python: `konversi_masuk.py`, `tanda_tangan.py`

Nama pustaka pihak ketiga dan istilah teknis tanpa padanan wajar tetap memakai bentuk aslinya: `pypdf`, `PDF`, `OCR`, `Celery`, `DJANGO_SECRET_KEY`.

Jangan memakai tanda pisah panjang (em dash) pada kode, templat, atau dokumentasi. Gunakan titik, koma, titik dua, atau tanda hubung biasa.

Contoh yang salah:

```python
def merge_pdfs(input_files, output_path):
    """Merge multiple PDFs into one."""
    result = PdfWriter()
```

Contoh yang benar:

```python
def gabung_pdf(daftar_berkas, jalur_keluaran):
    """Menggabungkan beberapa berkas PDF menjadi satu."""
    hasil = PdfWriter()
```

---

## 3. Menyiapkan Lingkungan

```bash
git clone https://github.com/hairift/Dokuvia.git
cd Dokuvia

python -m venv .venv
.venv/Scripts/activate        # Windows
source .venv/bin/activate     # Linux atau macOS

pip install -r requirements.txt
pip install -r requirements-dev.txt

cp .env.example .env
npm install
npm run build:css

python manage.py migrate
python manage.py runserver
```

Pastikan seluruh uji berjalan sebelum Anda mengubah apa pun:

```bash
python manage.py test
```

Keluaran yang diharapkan: `OK (skipped=3)`. Tiga uji dilewati bila LibreOffice tidak terpasang. Bila ada uji yang gagal pada kode yang belum Anda ubah, laporkan sebagai issue, jangan lanjutkan menulis kode di atasnya.

---

## 4. Alur Kerja Git

### 4.1 Membuat cabang

Selalu bekerja pada cabang, bukan langsung pada `main`.

```bash
git checkout main
git pull origin main
git checkout -b fitur/potong-margin
```

Pola nama cabang:

| Jenis | Pola | Contoh |
| --- | --- | --- |
| Fitur baru | `fitur/<ringkas>` | `fitur/potong-margin` |
| Perbaikan bug | `perbaikan/<ringkas>` | `perbaikan/lapisan-teks-ocr` |
| Dokumentasi | `dokumentasi/<ringkas>` | `dokumentasi/panduan-deployment` |
| Pemeliharaan | `pemeliharaan/<ringkas>` | `pemeliharaan/perbarui-pypdf` |

### 4.2 Menulis commit

Pesan commit ditulis dalam bahasa Indonesia, memakai bentuk imperatif, dan menjelaskan alasannya bila tidak jelas dari judulnya.

Contoh yang baik:

```
Tambah alat potong margin pada kategori atur
Perbaiki lapisan teks PDF tercari yang tidak dapat dicari
Hapus sandi dokumen dari parameter pekerjaan setelah selesai
Perketat validasi tanda tangan berkas unggahan
```

Contoh yang buruk:

```
update
fix bug
wip
perbaikan kecil
asdf
```

Satu commit berisi satu perubahan logis. Jangan mencampur perbaikan bug dengan penambahan fitur dalam satu commit.

### 4.3 Memeriksa sebelum mengirim

```bash
ruff check .
ruff format --check .
python manage.py test
```

Ketiganya harus bersih. Bila `ruff format --check` melaporkan berkas, jalankan `ruff format .` lalu commit ulang.

### 4.4 Membuka pull request

```bash
git push origin fitur/potong-margin
```

Buka pull request ke `main`. Sertakan:

- Apa yang diubah dan mengapa
- Cara mengujinya
- Tangkapan layar bila menyangkut antarmuka
- Catatan bila ada perubahan yang memengaruhi penyebaran

---

## 5. Menambah Alat Baru

Alat bersifat deklaratif. Tidak ada formulir yang ditulis tangan per alat.

### Langkah 1: fungsi layanan

Buat fungsi pada modul yang sesuai di `aplikasi/pemrosesan/layanan/`.

```python
from __future__ import annotations

from aplikasi.pemrosesan.konteks import GalatPemrosesan, KonteksPemrosesan
from aplikasi.pemrosesan.registri import daftarkan_layanan


@daftarkan_layanan("potong-margin")
def potong_margin(konteks: KonteksPemrosesan) -> None:
    """
    Memangkas margin atas dan bawah setiap halaman.

    Parameter:
        konteks: Konteks pemrosesan berisi berkas masukan dan parameter.
    """
    berkas = konteks.berkas_masukan[0]
    atas = int(konteks.parameter.get("atas", 10))
    bawah = int(konteks.parameter.get("bawah", 10))

    if atas < 0 or bawah < 0:
        raise GalatPemrosesan("Margin tidak boleh bernilai negatif.")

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

Aturan wajib:

- Gunakan `konteks.buka_pdf()` dan `konteks.simpan_pdf()`. Jangan membuka jalur berkas sendiri.
- Naikkan `GalatPemrosesan` dengan pesan berbahasa Indonesia yang dapat dibaca pengguna.
- Jangan memakai `shell=True` pada `subprocess`.
- Jangan menyimpan sandi ke berkas apa pun.
- Deklarasikan program luar pada atribut `mesin` alat.

### Langkah 2: entri katalog

Tambahkan satu `Alat` pada `aplikasi/alat_pdf/katalog.py`.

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

Kode alat hanya boleh berisi huruf kecil, angka, dan tanda hubung. Kode ini muncul pada URL, sehingga mengubahnya setelah rilis akan memutus tautan yang sudah beredar.

### Langkah 3: uji

Tulis uji yang membuka berkas hasil dan memeriksa isinya.

```python
def test_potong_margin_mengurangi_tinggi_halaman(self):
    """Memangkas margin atas dan bawah mengurangi tinggi kotak halaman."""
    pekerjaan = jalankan_alat(
        "potong-margin",
        [("dokumen.pdf", buat_pdf(1))],
        {"atas": 20, "bawah": 20},
    )

    self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI)

    hasil = berkas_tunggal(pekerjaan)
    halaman = baca_pdf(hasil).pages[0]

    self.assertAlmostEqual(float(halaman.mediabox.height), 841.89 - 40, places=1)
```

### Langkah 4: periksa registri

```bash
python manage.py shell -c "from aplikasi.pemrosesan.registri import periksa_kelengkapan; print(periksa_kelengkapan())"
```

`alat_tanpa_layanan` dan `layanan_tanpa_alat` harus kosong.

### Langkah 5: dokumentasi

Perbarui tiga berkas:

- `dokumentasi/DAFTAR_FITUR.md`, tambahkan baris pada kategori terkait
- `dokumentasi/MATRIKS_KELENGKAPAN_FITUR.md`, tambahkan status jujur
- `dokumentasi/CHANGELOG.md`, tambahkan pada bagian belum dirilis

---

## 6. Standar Kode

Proyek memakai `ruff` dengan konfigurasi pada `pyproject.toml`. Baris dibatasi 100 karakter. Aturan yang aktif: `E`, `F`, `I`, `UP`, `B`, `C4`, `SIM`, `DJ`.

Kebiasaan yang berlaku di seluruh basis kode:

- Sertakan `from __future__ import annotations` di awal setiap modul.
- Beri petunjuk tipe pada tanda tangan fungsi, termasuk `-> None`.
- Gunakan `pathlib.Path` untuk operasi jalur.
- Gunakan `with` untuk setiap pembukaan berkas.
- Tangkap pengecualian spesifik. Bila harus menangkap `Exception`, sertakan `# noqa: BLE001` beserta alasan singkat.
- Setiap modul memiliki docstring yang menjelaskan tujuannya.
- Hindari variabel satu huruf kecuali pada indeks perulangan atau pemahaman singkat.

### 6.1 Docstring

```python
def hitung_sidik_berkas(jalur: Path) -> str:
    """
    Menghitung sidik SHA-256 sebuah berkas.

    Parameter:
        jalur: Lokasi berkas yang akan dihitung.

    Hasil:
        Sidik SHA-256 dalam bentuk heksadesimal.

    Galat:
        GalatPemrosesan bila berkas tidak dapat dibaca.
    """
```

Bagian `Parameter`, `Hasil`, dan `Galat` ditulis hanya bila relevan. Fungsi tanpa argumen tidak perlu bagian `Parameter`.

### 6.2 Penanganan galat

```python
try:
    hasil = operasi_berisiko()
except (ValueError, OSError) as galat:
    raise GalatPemrosesan("Berkas tidak dapat dibaca.") from galat
```

Jangan biarkan pengecualian mentah dari pustaka keluar ke pengguna. Pengguna harus menerima kalimat yang dapat dipahami, bukan jejak tumpukan.

---

## 7. Standar Templat

- Setiap halaman penuh memperluas `templat/asas.html`.
- Potongan yang dipakai ulang diberi awalan garis bawah: `_parameter.html`.
- Semua teks yang dilihat pengguna dibungkus `{% trans %}` atau `{% blocktrans %}`.
- Ikon memakai `data-lucide="nama-ikon"`.
- Warna diambil dari variabel CSS, bukan nilai heksadesimal langsung, agar tema terang dan gelap bekerja.
- Jangan memakai `|safe` pada data yang berasal dari pengguna.
- Alpine.js memakai build CSP, sehingga ekspresi sebaris tidak diizinkan. Daftarkan komponen melalui `Alpine.data()` pada `aset_statis/js/komponen.js`.

---

## 8. Standar Uji

Aturan utama: **uji harus membuka berkas hasil dan memeriksa isinya.** Kode status 200 tidak membuktikan apa pun.

```python
# Buruk: hanya memeriksa status
self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI)

# Baik: memeriksa isi berkas hasil
hasil = berkas_tunggal(pekerjaan)
self.assertEqual(jumlah_halaman(hasil), 6)
self.assertIn("Laporan Keuangan Tahunan 1", teks_pdf(hasil))
```

Konvensi:

| Bagian | Awalan |
| --- | --- |
| Berkas | `uji_` |
| Kelas | `KelasUji` |
| Metode | `test_` |

Nama metode menjelaskan perilaku yang diharapkan, bukan nama fungsi yang diuji. Contoh baik: `test_pisah_pdf_menghasilkan_satu_berkas_per_halaman`.

Gunakan pembuat berkas dari `pengujian/berkas/pembuat.py`. Jangan menambahkan berkas biner ke repositori.

Alat yang memerlukan program luar memakai `@unittest.skipUnless`. Jangan menggantinya dengan uji yang selalu lolos.

Rincian lengkap ada pada [Panduan Pengujian](PANDUAN_PENGUJIAN.md).

---

## 9. Standar Dokumentasi

Dokumentasi ditulis dalam bahasa Indonesia, memakai Markdown, dan disimpan pada `dokumentasi/`.

Aturan:

- Nama berkas harus sama persis dengan kunci pada `DOKUMEN_PUBLIK` di `aplikasi/inti/views.py`. Bila tidak sama, halaman dokumentasi akan menghasilkan 404.
- Setiap dokumen dimulai dengan judul tingkat satu dan satu paragraf pembuka.
- Gunakan tabel untuk perbandingan dan daftar bernomor untuk langkah berurutan.
- Sertakan contoh perintah yang dapat disalin langsung.
- Akhiri dengan bagian bacaan lanjutan yang menautkan dokumen terkait.
- Jangan memakai tanda pisah panjang.
- Nyatakan keterbatasan terus terang. Dokumentasi yang mengklaim lebih dari kenyataan lebih merugikan daripada tidak ada dokumentasi.

---

## 10. Yang Ditinjau dalam Pull Request

| Aspek | Yang diperiksa |
| --- | --- |
| Bahasa | Seluruh penamaan, komentar, dan pesan dalam bahasa Indonesia |
| Uji | Uji baru ada, membuka berkas hasil, dan memeriksa isinya |
| Cakupan | Perubahan tidak memutus uji yang sudah ada |
| Gaya | `ruff check` dan `ruff format --check` bersih |
| Keamanan | Tidak ada rahasia yang tersimpan, tidak ada `shell=True`, tidak ada `|safe` pada data pengguna |
| Dokumentasi | Berkas terkait diperbarui |
| Ukuran | Satu pull request berisi satu perubahan logis |
| Riwayat | Commit dalam bahasa Indonesia, bentuk imperatif |

Pull request yang mengubah perilaku tetapi tidak memperbarui dokumentasi akan diminta melengkapinya. Pull request yang menambah alat tetapi tidak menambah uji akan ditolak.

---

## 11. Melaporkan Bug

Sertakan:

1. Langkah reproduksi yang pasti.
2. Hasil yang diharapkan.
3. Hasil yang sebenarnya terjadi.
4. Versi Dokuvia, versi Python, dan sistem operasi.
5. Keluaran `python manage.py periksa_mesin`.
6. Potongan log yang relevan, dengan data sensitif dihapus.

Bila bug menyangkut alat tertentu, sertakan kode alat dan parameter yang dipakai. Bila memungkinkan, lampirkan berkas uji minimal yang memicu masalah. Berkas yang dibuat dengan `pembuat.py` lebih baik daripada dokumen pribadi Anda.

Jangan melampirkan dokumen yang berisi data pribadi atau rahasia. Buat berkas contoh yang memicu masalah yang sama tanpa memuat data asli.

---

## 12. Mengusulkan Fitur

Buka issue dengan:

1. Masalah yang ingin diselesaikan, bukan solusi yang Anda bayangkan.
2. Siapa yang membutuhkan dan dalam situasi apa.
3. Bagaimana keadaan sekarang tanpa fitur itu.
4. Alternatif yang sudah Anda pertimbangkan.

Contoh yang baik: "Pengguna yang memproses laporan bulanan harus menggabung dan memberi nomor halaman secara terpisah, sehingga harus mengunggah berkas dua kali."

Contoh yang buruk: "Tambahkan tombol alur kerja."

Fitur yang menambah ketergantungan baru pada program luar perlu pembahasan lebih dahulu, karena memengaruhi kerumitan penyebaran.

---

## 13. Prioritas yang Dipegang

Bila harus memilih, urutan prioritas proyek adalah:

1. **Kebenaran.** Alat yang menghasilkan berkas salah lebih buruk daripada alat yang menolak bekerja.
2. **Kejujuran.** Pesan galat yang jelas lebih baik daripada keberhasilan palsu. Dokumentasi yang menyebut keterbatasan lebih baik daripada klaim berlebihan.
3. **Keamanan.** Data pengguna tidak boleh bocor, termasuk melalui log dan pesan galat.
4. **Kesederhanaan.** Satu sumber kebenaran lebih baik daripada tiga tempat yang harus diselaraskan.
5. **Kelengkapan.** Menambah alat kesembilan puluh lebih baik daripada menyempurnakan yang kedelapan puluh.
6. **Kecantikan.** Antarmuka yang rapi penting, tetapi tidak pernah di atas lima hal di atas.

---

## 14. Lisensi Kontribusi

Dengan mengirimkan kontribusi, Anda menyetujui bahwa kontribusi tersebut dilisensikan di bawah GNU AGPL-3.0, lisensi yang sama dengan proyek ini.

Anda menyatakan bahwa karya tersebut asli atau bahwa Anda memiliki hak untuk mengirimkannya, dan bahwa karya tersebut tidak melanggar hak pihak lain.

---

## 15. Bacaan Lanjutan

- [Panduan Pengembangan](PANDUAN_PENGEMBANGAN.md) untuk alur kerja teknis
- [Panduan Pengujian](PANDUAN_PENGUJIAN.md) untuk cara menulis uji yang benar
- [Arsitektur Sistem](ARSITEKTUR_SISTEM.md) untuk memahami struktur keseluruhan
- [Dokumentasi Keamanan](DOKUMENTASI_KEAMANAN.md) untuk standar keamanan
- [Struktur Proyek](STRUKTUR_PROYEK.md) untuk peta berkas
