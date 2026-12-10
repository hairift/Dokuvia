# Panduan Pengujian

Dokuvia memiliki 191 uji otomatis. Dokumen ini menjelaskan cara menjalankannya, bagaimana uji disusun, dan aturan yang dipakai agar uji benar-benar membuktikan sesuatu.

---

## 1. Menjalankan Uji

```bash
python manage.py test
```

Keluaran yang diharapkan:

```
Found 191 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
............................................................
----------------------------------------------------------------------
Ran 191 tests in 61.609s

OK (skipped=4)
```

Tiga uji dilewati ketika LibreOffice tidak terpasang. Ini bukan kegagalan. Uji tersebut memeriksa konversi dokumen kantor dan secara eksplisit melewati dirinya sendiri bila program luar tidak tersedia.

### 1.1 Menjalankan sebagian

```bash
# Satu modul
python manage.py test pengujian.uji.uji_alat_atur

# Satu kelas
python manage.py test pengujian.uji.uji_alat_atur.KelasUjiAturHalaman

# Satu metode
python manage.py test pengujian.uji.uji_alat_atur.KelasUjiAturHalaman.test_gabung_pdf
```

### 1.2 Menjalankan dengan pencatatan lebih rinci

```bash
python manage.py test --verbosity 2
```

Berguna ketika ada uji yang gagal dan Anda ingin melihat nama setiap uji saat dijalankan.

### 1.3 Menghentikan pada kegagalan pertama

```bash
python manage.py test --failfast
```

Hemat waktu ketika sedang memperbaiki sesuatu yang membuat banyak uji gagal sekaligus.

### 1.4 Menjaga basis data uji

```bash
python manage.py test --keepdb
```

Mempercepat jalannya uji berikutnya karena basis data uji tidak dibuat ulang. Berguna saat mengulang uji berkali-kali.

### 1.5 Mengukur cakupan

```bash
coverage run --source=aplikasi manage.py test
coverage report -m
coverage html
```

Laporan HTML ditulis ke `htmlcov/`.

### 1.6 Melalui pytest

Proyek juga dikonfigurasi untuk pytest pada `pyproject.toml`:

```bash
pytest
pytest pengujian/uji/uji_alat_ocr.py -v
```

Konfigurasinya menyertakan `python_files = ["uji_*.py"]` sehingga penemuan berkas uji konsisten dengan penjalan bawaan.

---

## 2. Struktur Berkas Uji

```
pengujian/
├── penjalan.py              PenjalanUji, penyesuai penemuan berkas
├── berkas/
│   └── pembuat.py           pembuat berkas uji
└── uji/
    ├── alat_bantu.py        jalankan_alat() dan pembaca hasil
    ├── uji_registri.py             15 uji
    ├── uji_alat_atur.py            16 uji
    ├── uji_alat_konversi.py        23 uji
    ├── uji_alat_sunting.py         19 uji
    ├── uji_alat_optimasi.py         8 uji
    ├── uji_alat_keamanan.py        16 uji
    ├── uji_alat_ocr.py             15 uji
    ├── uji_alat_lanjutan.py         8 uji
    ├── uji_akun.py                 20 uji
    ├── uji_keamanan_situs.py       19 uji
    ├── uji_halaman.py              19 uji
    └── uji_pembaca_penyunting.py   13 uji
```

Jumlah total 191.

### 2.1 Mengapa ada penjalan khusus

Penjalan bawaan Django mencari berkas berawalan `test`. Konvensi bahasa proyek memakai awalan `uji`, sehingga tanpa penyesuaian, `manage.py test` akan menemukan nol uji.

`pengujian/penjalan.py` mengatasi ini:

```python
POLA_BERKAS = "uji_*.py"
POLA_BAWAAN_DJANGO = "test*.py"

class PenjalanUji(DiscoverRunner):
    def __init__(self, *args, **kwargs):
        pola = kwargs.get("pattern")
        if not pola or pola == POLA_BAWAAN_DJANGO:
            kwargs["pattern"] = POLA_BERKAS
        super().__init__(*args, **kwargs)
```

Penyesuaian dilakukan di dalam `__init__`, bukan sebagai atribut kelas, karena `manage.py test` selalu mengirimkan `--pattern` secara eksplisit dengan nilai bawaan. Atribut kelas akan tertimpa. Selain itu, `test_name_patterns` sengaja tidak dipakai, karena penyaring itu hanya menerima kelas bernama `Test*`.

Penjalan didaftarkan melalui `TEST_RUNNER` pada `konfigurasi/pengaturan/pengujian.py`.

### 2.2 Konvensi penamaan

| Bagian | Awalan | Contoh |
| --- | --- | --- |
| Berkas | `uji_` | `uji_alat_ocr.py` |
| Kelas | `KelasUji` | `KelasUjiAlatOcr` |
| Metode | `test_` | `test_ocr_pdf_menghasilkan_teks` |

Nama metode uji memakai bahasa Indonesia dan menjelaskan perilaku yang diharapkan, bukan nama fungsi yang diuji. Contoh yang baik: `test_gabung_pdf_menggabungkan_tiga_berkas`. Contoh yang buruk: `test_gabung`, `test_1`, `test_fungsi`.

---

## 3. Aturan Utama: Periksa Isi, Bukan Status

Ini aturan terpenting pada pengujian Dokuvia.

**Uji tidak boleh berhenti pada pemeriksaan kode status HTTP.** Balasan 200 hanya berarti server tidak melaporkan galat. Balasan 200 dapat menyertai berkas kosong, berkas rusak, atau berkas yang isinya salah.

Setiap uji yang menjalankan alat wajib membuka berkas hasil dan memeriksa isinya.

Contoh yang benar:

```python
def test_gabung_pdf_menggabungkan_tiga_berkas(self):
    """Menggabungkan tiga PDF menghasilkan satu berkas dengan jumlah halaman benar."""
    pekerjaan = jalankan_alat(
        "gabung-pdf",
        [
            ("a.pdf", buat_pdf(2)),
            ("b.pdf", buat_pdf(3)),
            ("c.pdf", buat_pdf(1)),
        ],
    )

    self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI)
    hasil = berkas_tunggal(pekerjaan)

    # Buka berkas hasil dan hitung halamannya sungguhan.
    self.assertEqual(jumlah_halaman(hasil), 6)

    # Pastikan teks dari setiap berkas masukan benar-benar ada.
    teks = teks_pdf(hasil)
    self.assertIn("Laporan Keuangan Tahunan 1", teks)
```

Contoh yang tidak memadai:

```python
def test_gabung_pdf(self):
    """Buruk: hanya memeriksa bahwa tidak ada galat."""
    pekerjaan = jalankan_alat("gabung-pdf", [("a.pdf", buat_pdf(2))])
    self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI)
    self.assertTrue(pekerjaan.berkas.exists())
```

Uji kedua tidak akan menangkap bug yang menghasilkan PDF kosong. Uji pertama akan.

Aturan turunannya:

- Untuk berkas PDF, periksa jumlah halaman dan teks yang terekstrak.
- Untuk berkas teks, baca isinya dan cari penanda yang diharapkan.
- Untuk gambar, buka dengan Pillow dan periksa ukuran serta modusnya.
- Untuk ZIP, buka dan periksa daftar anggotanya.
- Untuk DOCX, XLSX, dan PPTX, buka dengan pustaka masing-masing dan periksa isinya.
- Untuk JSON, urai dan periksa kunci serta nilainya.

---

## 4. Pembuat Berkas Uji

`pengujian/berkas/pembuat.py` menyediakan berkas uji yang deterministik. Tidak ada berkas biner yang disimpan di repositori, sehingga repositori tetap ringan dan tidak ada berkas biner yang perlu diperbarui.

Konstanta yang dipakai:

```python
TEKS_PENANDA = "RAHASIA-DOKUVIA-UJI"
TEKS_JUDUL = "Laporan Keuangan Tahunan"
SANDI_SERTIFIKAT_UJI = "uji12345"
```

Fungsi yang tersedia:

| Fungsi | Hasil |
| --- | --- |
| `buat_pdf(jumlah_halaman=2, judul=TEKS_JUDUL, teks_tambahan=TEKS_PENANDA, dengan_gambar=False, ukuran=(595.28, 841.89))` | PDF berisi teks yang dapat diekstrak kembali |
| `buat_pdf_pindaian(...)` | PDF berisi gambar saja, tanpa lapisan teks, untuk menguji OCR |
| `buat_pdf_tabel(jumlah_baris=4)` | PDF berisi tabel dengan garis, untuk menguji ekstraksi tabel |
| `buat_png(ukuran=(600, 400), warna=(59, 130, 246))` | PNG berwarna solid |
| `buat_jpg(ukuran=(600, 400))` | JPEG berwarna solid |
| `buat_txt(isi=...)` | Berkas teks biasa |
| `buat_html(isi="")` | Berkas HTML |
| `buat_docx()` | Dokumen Word berisi teks penanda |
| `buat_xlsx()` | Lembar kerja berisi data penanda |
| `buat_pptx()` | Presentasi berisi satu slide penanda |
| `buat_zip(isi=None)` | Arsip ZIP |
| `buat_sertifikat_p12(nama="Dokuvia Uji", sandi=SANDI_SERTIFIKAT_UJI)` | Sertifikat PKCS#12 untuk menguji tanda tangan digital |
| `unggah(nama, isi)` | `SimpleUploadedFile` siap dipakai pada permintaan uji |
| `simpan_sementara(direktori, nama, isi)` | Menulis berkas ke direktori sementara dan mengembalikan jalurnya |

Fungsi `buat_pdf()` menulis empat baris teks pada setiap halaman dengan isi yang berbeda, sehingga uji dapat membedakan halaman dan memastikan teks dari berkas tertentu benar-benar ikut tergabung.

---

## 5. Alat Bantu Uji Alat

`pengujian/uji/alat_bantu.py` menyediakan jalur pintas untuk menjalankan alat melalui mesin sungguhan.

```python
def jalankan_alat(
    kode: str,
    berkas: list[tuple[str, bytes]],
    parameter: dict | None = None,
    pengguna=None,
    kunci_tamu: str = "",
) -> PekerjaanPemrosesan:
```

Fungsi ini membuat rekaman pekerjaan, menyimpan berkas masukan melalui `simpan_unggahan()` yang sesungguhnya, lalu memanggil `jalankan_pekerjaan()`. Artinya, uji melewati seluruh rantai: validasi, penyimpanan, mesin, layanan, penyimpanan hasil, dan pencatatan berkas. Tidak ada lapisan tiruan.

Pembaca hasil:

| Fungsi | Kegunaan |
| --- | --- |
| `keluaran(pekerjaan)` | Daftar `BerkasDokumen` hasil, terurut |
| `berkas_tunggal(pekerjaan)` | Satu berkas hasil, gagal bila jumlahnya bukan satu |
| `baca_pdf(berkas)` | `PdfReader` dari berkas hasil |
| `teks_pdf(berkas)` | Seluruh teks hasil digabung |
| `jumlah_halaman(berkas)` | Jumlah halaman PDF hasil |
| `baca_teks(berkas)` | Isi berkas teks sebagai string |
| `baca_zip(berkas)` | `ZipFile` dari hasil |
| `buka_gambar(berkas)` | `PIL.Image` dari hasil |
| `isi_media(berkas)` | Byte mentah berkas hasil |

Contoh pemakaian untuk alat yang menghasilkan banyak berkas:

```python
def test_pisah_pdf_menghasilkan_satu_berkas_per_halaman(self):
    """Memisahkan PDF tiga halaman menghasilkan tiga berkas dan satu ZIP."""
    pekerjaan = jalankan_alat("pisah-pdf", [("dokumen.pdf", buat_pdf(3))])

    nama = {berkas.nama_asli for berkas in keluaran(pekerjaan)}

    # Hasil mencakup tiga PDF individual dan satu arsip ZIP.
    pdf = [n for n in nama if n.endswith(".pdf")]
    zip_ = [n for n in nama if n.endswith(".zip")]

    self.assertEqual(len(pdf), 3)
    self.assertEqual(len(zip_), 1)
```

Perhatikan penggunaan himpunan. Tanpa itu, uji akan menghitung berkas yang sama dua kali bila nama muncul pada daftar dan pada arsip.

---

## 6. Cakupan Uji

### 6.1 `uji_registri.py` (15 uji)

Memeriksa bahwa registri konsisten: setiap alat memiliki layanan, tidak ada layanan yang menunjuk kode tidak dikenal, jumlah alat sesuai, setiap parameter memiliki jenis yang sah, dan penanda rahasia bekerja.

### 6.2 `uji_alat_atur.py` (16 uji)

Kategori Atur Halaman. Menggabung, memisah, memutar, memotong, menyusun ulang, menambah halaman kosong, mengubah orientasi dan ukuran. Setiap uji membuka hasil dan memeriksa jumlah halaman serta teksnya.

### 6.3 `uji_alat_konversi.py` (23 uji)

Kategori Konversi. Konversi ke PDF dan dari PDF. Uji yang memerlukan LibreOffice dilewati bila program itu tidak ada, dengan `@unittest.skipUnless`. Konversi dari PDF yang tidak memerlukan program luar selalu dijalankan.

### 6.4 `uji_alat_sunting.py` (19 uji)

Kategori Sunting dan Anotasi. Termasuk uji yang memastikan sorotan, garis bawah, dan coretan benar-benar menghasilkan anotasi PDF yang dapat dihapus dan diratakan. Ini uji yang menemukan bug nyata pada versi awal.

### 6.5 `uji_alat_optimasi.py` (8 uji)

Kategori Optimasi. Memeriksa bahwa kompresi benar-benar memperkecil ukuran, bahwa optimasi gambar berhasil mengganti gambar tertanam, dan bahwa ratakan PDF menghasilkan halaman tanpa teks yang dapat diekstrak.

### 6.6 `uji_alat_keamanan.py` (16 uji)

Kategori Keamanan. Kunci dan buka kunci dengan sandi, enkripsi, izin, verifikasi integritas, tanda tangan digital dengan sertifikat yang dibuat saat uji, verifikasi tanda tangan, dan perbandingan dokumen. Termasuk uji yang memastikan sandi tidak tersimpan pada basis data setelah pemrosesan.

### 6.7 `uji_alat_ocr.py` (15 uji)

Kategori OCR. Menggunakan PDF pindaian yang benar-benar berupa gambar. Memeriksa bahwa lapisan teks hasil `pdf-tercari` benar-benar dapat dicari, bukan sekadar ada.

### 6.8 `uji_alat_lanjutan.py` (8 uji)

Kategori Lanjutan. Informasi dokumen, inspektur metadata, ekstraksi lampiran, pratinjau halaman, validasi PDF/A, dan penyusunan gambar menjadi PDF.

### 6.9 `uji_akun.py` (20 uji)

Pendaftaran, masuk, keluar, lupa sandi, atur ulang sandi, verifikasi surel, pengaturan profil, ubah sandi, pengaturan tampilan, keamanan sesi, dan penghapusan akun.

### 6.10 `uji_keamanan_situs.py` (19 uji)

Header keamanan, CSRF, pembatasan laju, validasi tanda tangan berkas, penolakan berkas yang menyamar, pemeriksaan kepemilikan, dan penanganan galat.

### 6.11 `uji_halaman.py` (19 uji)

Halaman publik dan halaman yang memerlukan sesi. Beranda, katalog, detail alat, dokumentasi, Tentang, Privasi, Lisensi, dasbor, riwayat, ruang kerja, dan halaman galat.

### 6.12 `uji_pembaca_penyunting.py` (13 uji)

Pembaca dokumen dan penyunting. Render halaman, pencarian teks, informasi dokumen, dan penerapan suntingan.

---

## 7. Contoh Uji Lengkap

Berikut uji yang memeriksa bahwa alat benar-benar bekerja, bukan hanya tidak melaporkan galat.

```python
"""Uji alat pada kategori OCR."""

from __future__ import annotations

import unittest

from django.test import TestCase

from aplikasi.pemrosesan.layanan.ocr import mesin_ocr_tersedia
from aplikasi.pemrosesan.models import StatusPekerjaan
from pengujian.berkas.pembuat import TEKS_PENANDA, buat_pdf_pindaian
from pengujian.uji.alat_bantu import (
    berkas_tunggal,
    baca_pdf,
    baca_teks,
    jalankan_alat,
    jumlah_halaman,
    teks_pdf,
)


class KelasUjiAlatOcr(TestCase):
    """Menguji alat OCR dan PDF dapat dicari."""

    @unittest.skipUnless(mesin_ocr_tersedia(), "Tesseract tidak tersedia")
    def test_ocr_pdf_menghasilkan_teks_yang_dapat_dibaca(self):
        """OCR pada PDF pindaian menghasilkan berkas teks berisi kata yang dikenali."""
        pekerjaan = jalankan_alat("ocr-pdf", [("pindaian.pdf", buat_pdf_pindaian(1))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI)

        hasil = berkas_tunggal(pekerjaan)
        teks = baca_teks(hasil)

        self.assertTrue(teks.strip(), "Berkas teks hasil OCR kosong.")
        self.assertIn(TEKS_PENANDA.split("-")[0], teks.upper())

    @unittest.skipUnless(mesin_ocr_tersedia(), "Tesseract tidak tersedia")
    def test_pdf_tercari_menghasilkan_lapisan_teks_yang_dapat_dicari(self):
        """PDF tercari tetap berisi halaman yang sama dan teksnya dapat diekstrak."""
        pekerjaan = jalankan_alat("pdf-tercari", [("pindaian.pdf", buat_pdf_pindaian(2))])

        self.assertEqual(pekerjaan.status, StatusPekerjaan.SELESAI)

        hasil = berkas_tunggal(pekerjaan)

        # Jumlah halaman harus tetap sama seperti masukan.
        self.assertEqual(jumlah_halaman(hasil), 2)

        # Yang diuji bukan keberadaan berkas, melainkan bahwa lapisan teksnya
        # benar-benar dapat diekstrak kembali.
        teks = teks_pdf(hasil)
        self.assertTrue(teks.strip(), "Lapisan teks tidak dapat diekstrak.")
```

Perhatikan bahwa uji ini memeriksa tiga hal berbeda: status pekerjaan, jumlah halaman, dan isi teks yang benar-benar terekstrak. Ketiganya diperlukan.

---

## 8. Uji yang Melewatkan Diri Sendiri

Program luar mungkin tidak tersedia pada mesin pengembang. Uji yang bergantung padanya tidak boleh gagal, tetapi juga tidak boleh berpura-pura berhasil.

Pola yang dipakai:

```python
import unittest

from aplikasi.pemrosesan.layanan.konversi_masuk import mesin_konversi_tersedia

@unittest.skipUnless(mesin_konversi_tersedia(), "LibreOffice tidak tersedia")
def test_word_ke_pdf_menghasilkan_pdf_yang_dapat_dibuka(self):
    ...
```

Keluaran `OK (skipped=4)` berarti tiga uji dilewati karena LibreOffice tidak ada. Ini bukan tanda bahwa uji rusak. Ini tanda bahwa lingkungan tidak lengkap, dan harus dinyatakan terus terang pada laporan.

Jangan pernah mengganti `skipUnless` dengan uji yang selalu lolos. Uji yang selalu lolos lebih berbahaya daripada uji yang dilewati, karena memberi kesan palsu bahwa sesuatu sudah diperiksa.

---

## 9. Uji yang Menemukan Bug Nyata

Enam bug produksi ditemukan oleh rangkaian uji ini. Semuanya adalah bug yang tidak akan terlihat tanpa memeriksa isi berkas hasil.

| Bug | Gejala | Cara uji menemukannya |
| --- | --- | --- |
| Lapisan teks PDF tercari tidak dapat dicari | Berkas terbentuk, ukuran wajar, tetapi pencarian tidak menemukan apa pun | Uji mengekstrak teks dari hasil dan menemukannya kosong |
| Optimasi gambar selalu gagal | Pesan "dokumen tidak memiliki gambar" padahal ada gambar | Uji memeriksa bahwa gambar tertanam benar-benar diganti |
| Anotasi penanda tidak dapat dihapus | `hapus-anotasi` melaporkan berhasil tetapi penanda tetap ada | Uji menjalankan sorot lalu hapus, dan memeriksa jumlah anotasi |
| Metadata tanda tangan salah nama kunci | Tanda tangan digital selalu gagal | Uji menandatangani lalu memverifikasi |
| Berkas tertutup sebelum diverifikasi | Verifikasi tanda tangan gagal dengan galat aliran tertutup | Uji memverifikasi hasil tanda tangan |
| Ekstraksi tabel tidak pernah menemukan tabel | Selalu melaporkan tidak ada tabel | Uji membuat PDF berisi tabel dan memeriksa CSV hasilnya |

Selain itu, satu cacat keamanan ditemukan: sandi dokumen tersimpan dalam teks biasa pada kolom `parameter` dan ditampilkan pada halaman status. Uji yang memeriksa isi basis data setelah pemrosesan menangkapnya.

---

## 10. Menulis Uji Baru

Ketika menambah alat, tulis uji sebelum menyatakan alat itu selesai.

Langkahnya:

1. Buat kelas uji pada modul yang sesuai, atau buat modul baru bila kategorinya baru.
2. Gunakan `jalankan_alat()` agar seluruh rantai ikut diuji.
3. Buka berkas hasil dan periksa isinya.
4. Tambahkan uji untuk kasus gagal: berkas kosong, parameter di luar rentang, berkas dengan format salah.
5. Jalankan seluruh rangkaian, bukan hanya uji baru Anda.

Daftar periksa untuk uji alat baru:

- [ ] Berkas hasil benar-benar dibuka dan isinya diperiksa
- [ ] Jumlah halaman atau ukuran diperiksa bila relevan
- [ ] Teks penanda dicari pada hasil bila alat memindahkan teks
- [ ] Kasus galat diuji, bukan hanya kasus berhasil
- [ ] Parameter wajib yang kosong menghasilkan pesan galat yang jelas
- [ ] Alat yang memerlukan program luar memakai `skipUnless`
- [ ] Uji tidak bergantung pada berkas di luar `pembuat.py`
- [ ] Uji tidak bergantung pada urutan pelaksanaan uji lain

---

## 11. Kesalahan Umum dalam Menulis Uji

**Memeriksa kode status saja.** Ini kesalahan paling sering. Balasan 200 tidak membuktikan apa pun tentang isi berkas.

**Memakai `assertTrue(pekerjaan.berkas.exists())`.** Keberadaan rekaman tidak membuktikan berkas fisiknya ada, dan tidak membuktikan isinya benar.

**Menganggap galat sebagai keberhasilan.** Uji yang memeriksa `self.assertIsNotNone(pekerjaan.galat)` justru mengunci perilaku salah.

**Menghitung berkas tanpa himpunan.** Hasil yang mencakup berkas individual dan arsip ZIP-nya akan terhitung dua kali.

**Memakai sandi yang mengandung kata terlarang.** Validator menolak sandi yang memuat `sandi` atau `dokuvia`. Gunakan pola seperti `MelatiOren2026`.

**Memanggil `create_user(password=...)`.** Pengelola pengguna kustom memakai `sandi=`, bukan `password=`.

**Mengandalkan `/tmp`.** Lingkungan uji mungkin tidak mengizinkan penulisan ke sana. Gunakan `tempfile` atau direktori di dalam proyek.

**Membuat berkas uji secara manual.** Gunakan `pembuat.py` agar konsisten dan agar tidak ada berkas biner di repositori.

**Menjalankan uji tanpa membaca keluarannya.** Uji yang dilewati bukan uji yang lolos. Periksa jumlah `skipped` dan pahami alasannya.

---

## 12. Uji Manual yang Tetap Diperlukan

Uji otomatis tidak mencakup segalanya. Yang perlu diperiksa manusia:

**Tampilan pada peramban sungguhan.** Tata letak, responsivitas, dan tema gelap tidak dapat diperiksa oleh uji Django.

**Tombol mata pada kolom sandi.** Uji memastikan tombolnya ada; memastikan tombolnya bekerja memerlukan peramban.

**Pembaca dan penyunting.** Interaksi gulir, pencarian, dan penempatan suntingan perlu dicoba langsung.

**Kualitas konversi.** Uji memastikan PDF hasil dapat dibuka dan berisi teks. Uji tidak dapat menilai apakah tata letaknya bagus.

**Kualitas OCR.** Uji memastikan ada teks yang dikenali. Uji tidak dapat menilai apakah teksnya masuk akal untuk dokumen nyata.

**Surel sungguhan.** Uji memakai backend konsol. Pengiriman melalui SMTP perlu diuji pada lingkungan nyata.

**Pemulihan cadangan.** Hanya dapat diuji dengan benar-benar memulihkan.

---

## 13. Bacaan Lanjutan

- [Panduan Pengembangan](PANDUAN_PENGEMBANGAN.md) untuk alur kerja dan konvensi kode
- [Arsitektur Sistem](ARSITEKTUR_SISTEM.md) untuk memahami alur yang diuji
- [Matriks Kelengkapan Fitur](MATRIKS_KELENGKAPAN_FITUR.md) untuk status nyata setiap alat
- [Panduan Kontribusi](PANDUAN_KONTRIBUSI.md) untuk aturan pengiriman perubahan
