# Dokumentasi API

Dokuvia tidak menyediakan API publik dengan token. Seluruh titik akhir di bawah ini bersifat internal: dipakai oleh antarmuka aplikasi sendiri melalui HTMX dan JavaScript, dan semuanya memerlukan sesi yang sah.

Dokumen ini mendokumentasikannya secara lengkap karena berguna untuk pemantauan, integrasi internal, dan pengujian.

---

## 1. Prinsip Umum

**Autentikasi.** Tidak ada header `Authorization`. Sesi dipakai melalui cookie `sessionid`. Untuk pekerjaan yang dibuat tanpa akun, kepemilikan diverifikasi melalui kunci tamu yang tersimpan pada sesi.

**Format.** Balasan berupa JSON dengan `Content-Type: application/json`, kecuali titik akhir yang mengembalikan potongan HTML atau berkas biner.

**Kode status yang dipakai.**

| Kode | Arti |
| --- | --- |
| 200 | Berhasil |
| 302 | Pengalihan, misalnya setelah mengirim formulir |
| 400 | Parameter tidak sah |
| 403 | Tidak memiliki izin, atau CSRF gagal |
| 404 | Objek tidak ditemukan atau bukan milik peminta |
| 405 | Metode HTTP tidak diizinkan |
| 429 | Batas laju terlampaui |
| 503 | Layanan tidak sehat |

**Perbedaan 404 dan 403.** Untuk objek milik orang lain, sistem mengembalikan 404, bukan 403. Alasannya, 403 akan mengonfirmasi bahwa objek tersebut ada. Dengan 404, keberadaan objek tidak bocor.

**CSRF.** Setiap permintaan POST wajib menyertakan token CSRF, baik melalui bidang `csrfmiddlewaretoken` pada formulir maupun header `X-CSRFToken`. Permintaan tanpa token ditolak dengan 403.

**Batas laju.** Kategori dan batasnya:

| Kategori | Batas | Jendela | Berlaku pada |
| --- | --- | --- | --- |
| `umum` | 240 permintaan | 60 detik | Semua permintaan GET |
| `unggah` | 30 permintaan | 60 detik | POST ke halaman alat |
| `masuk` | 12 permintaan | 300 detik | POST masuk |
| `daftar` | 6 permintaan | 900 detik | POST pendaftaran |
| `lupa_sandi` | 5 permintaan | 900 detik | POST lupa sandi |

Ketika batas terlampaui, balasan berstatus 429. Untuk permintaan HTMX, balasannya berupa teks biasa. Untuk permintaan lain, berupa halaman 429.

---

## 2. Ringkasan Titik Akhir

### Halaman dan utilitas

| Metode | Jalur | Kegunaan |
| --- | --- | --- |
| GET | `/` | Beranda publik |
| GET | `/tentang/` | Halaman Tentang |
| GET | `/privasi/` | Halaman Kebijakan Privasi |
| GET | `/lisensi/` | Halaman Lisensi |
| GET | `/dokumentasi/` | Indeks dokumentasi |
| GET | `/dokumentasi/<slug>/` | Satu dokumen |
| GET | `/kesehatan/` | Pemeriksaan kesehatan menyeluruh |
| GET | `/kesehatan/ringkas/` | Ringkasan ketersediaan mesin |
| GET | `/robots.txt` | Berkas robots |
| GET | `/sitemap.xml` | Peta situs |
| POST | `/ganti-tema/` | Menyimpan preferensi tema |
| POST | `/ganti-bahasa/` | Mengubah bahasa antarmuka |

### Autentikasi

| Metode | Jalur | Kegunaan |
| --- | --- | --- |
| GET, POST | `/masuk/` | Masuk |
| GET, POST | `/daftar/` | Pendaftaran |
| POST | `/keluar/` | Keluar |
| GET, POST | `/lupa-sandi/` | Meminta tautan atur ulang sandi |
| GET, POST | `/atur-ulang-sandi/<token>/` | Menetapkan sandi baru |
| GET | `/verifikasi-surel/<token>/` | Memverifikasi surel |
| POST | `/verifikasi-surel/kirim-ulang/` | Mengirim ulang verifikasi |

### Alat dan pemrosesan

| Metode | Jalur | Kegunaan |
| --- | --- | --- |
| GET | `/alat/` | Katalog alat, mendukung `?q=` dan `?kategori=` |
| GET, POST | `/alat/<kode>/` | Halaman alat dan pengiriman pekerjaan |
| GET | `/pekerjaan/<id>/` | Halaman status |
| GET | `/pekerjaan/<id>/status/` | Potongan HTML status untuk HTMX |
| GET | `/pekerjaan/<id>/status.json` | Status dalam JSON |
| GET | `/pekerjaan/<id>/unduh/<id-berkas>/` | Unduh berkas hasil |
| POST | `/pekerjaan/<id>/hapus/` | Menghapus pekerjaan beserta berkasnya |
| POST | `/pekerjaan/<id>/batalkan/` | Membatalkan pekerjaan yang masih menunggu |

### Pembaca dan penyunting

| Metode | Jalur | Kegunaan |
| --- | --- | --- |
| GET | `/pembaca/<id-berkas>/` | Antarmuka pembaca |
| GET | `/pembaca/<id-berkas>/halaman/<nomor>.png` | Render satu halaman |
| GET | `/pembaca/<id-berkas>/teks.json` | Teks setiap halaman |
| GET | `/pembaca/<id-berkas>/info.json` | Informasi teknis dokumen |
| GET | `/penyunting/<id-berkas>/` | Antarmuka penyunting |
| POST | `/penyunting/<id-berkas>/terapkan/` | Menerapkan suntingan |

### Ruang kerja, riwayat, dasbor

| Metode | Jalur | Kegunaan |
| --- | --- | --- |
| GET | `/ruang-kerja/` | Daftar dokumen tersimpan |
| POST | `/ruang-kerja/simpan/<id-berkas>/` | Menyimpan berkas ke ruang kerja |
| GET | `/ruang-kerja/<id>/buka/` | Membuka dokumen tersimpan |
| POST | `/ruang-kerja/<id>/hapus/` | Menghapus dari ruang kerja |
| POST | `/ruang-kerja/<id>/favorit/` | Mengubah penanda favorit |
| GET | `/riwayat/` | Daftar pekerjaan |
| GET | `/riwayat/aktivitas/` | Catatan aktivitas |
| GET | `/dasbor/` | Ringkasan aktivitas |
| GET | `/dasbor/statistik.json` | Data statistik untuk grafik |

### Pengaturan akun

| Metode | Jalur | Kegunaan |
| --- | --- | --- |
| GET, POST | `/pengaturan/profil/` | Profil |
| GET, POST | `/pengaturan/sandi/` | Ubah sandi |
| GET, POST | `/pengaturan/tampilan/` | Tema dan bahasa |
| GET, POST | `/pengaturan/keamanan/` | Sesi aktif |
| GET, POST | `/pengaturan/privasi/` | Preferensi privasi |
| POST | `/pengaturan/keamanan/sesi/<id>/cabut/` | Mencabut satu sesi |
| POST | `/pengaturan/privasi/hapus-akun/` | Menghapus akun |

---

## 3. Pemeriksaan Kesehatan

### `GET /kesehatan/`

Tidak memerlukan sesi. Dipakai oleh `HEALTHCHECK` pada Docker dan oleh pemantauan.

```json
{
  "status": "sehat",
  "pemeriksaan": {
    "basis_data": { "status": "sehat" },
    "penyimpanan": { "status": "sehat" },
    "mesin_konversi": {
      "status": "tersedia",
      "keterangan": "LibreOffice untuk konversi dokumen kantor."
    },
    "mesin_ocr": {
      "status": "tersedia",
      "keterangan": "Tesseract untuk pengenalan teks."
    },
    "registri_alat": {
      "status": "lengkap",
      "jumlah_alat": 82,
      "alat_tanpa_layanan": [],
      "layanan_tanpa_alat": []
    },
    "antrean": { "mode": "sebaris" }
  }
}
```

Kode status 200 bila semuanya sehat, 503 bila ada pemeriksaan yang gagal. Yang memengaruhi `status` hanya kegagalan basis data dan penyimpanan. Ketiadaan LibreOffice atau Tesseract tidak membuat layanan dianggap tidak sehat, karena aplikasi tetap berfungsi untuk alat lain.

Nilai `mesin_konversi.status` dan `mesin_ocr.status` dapat berupa `tersedia` atau `tidak_tersedia`. Nilai `registri_alat.status` dapat berupa `lengkap` atau `tidak_lengkap`.

### `GET /kesehatan/ringkas/`

```json
{
  "konversi": false,
  "ocr": true,
  "bahasa_ocr": ["eng", "ind", "osd"],
  "mode_antrean": "sebaris"
}
```

`konversi` dan `ocr` berupa boolean. `bahasa_ocr` berisi daftar bahasa yang benar-benar terpasang pada Tesseract, bukan daftar yang diminta pada pengaturan.

---

## 4. Status Pekerjaan

### `GET /pekerjaan/<id>/status.json`

Memerlukan sesi pemilik pekerjaan, atau kunci tamu yang cocok. Mengembalikan 404 bila tidak berhak.

```json
{
  "id": "3f2a9c1e-8b4d-4a71-9f30-6d2e5c8a1b47",
  "kode_alat": "gabung-pdf",
  "nama_alat": "Gabungkan PDF",
  "status": "selesai",
  "status_label": "Selesai",
  "kemajuan": 100,
  "pesan": "Dokumen berhasil digabungkan",
  "galat": "",
  "jumlah_halaman_keluaran": 12,
  "ukuran_keluaran": 845231,
  "sisa_detik": 604120,
  "berkas": [
    {
      "id": "9a1c7f30-2b6e-4d58-8c11-7f3e2a9d4b60",
      "nama": "hasil-gabungan.pdf",
      "ukuran": 845231,
      "tipe": "application/pdf",
      "tautan": "/pekerjaan/3f2a9c1e-8b4d-4a71-9f30-6d2e5c8a1b47/unduh/9a1c7f30-2b6e-4d58-8c11-7f3e2a9d4b60/?token=..."
    }
  ]
}
```

Keterangan bidang:

| Bidang | Makna |
| --- | --- |
| `status` | Salah satu dari `menunggu`, `antrean`, `diproses`, `selesai`, `gagal`, `kedaluwarsa`, `dibatalkan` |
| `status_label` | Bentuk yang dapat dibaca manusia |
| `kemajuan` | Bilangan bulat 0 sampai 100 |
| `pesan` | Tahap terakhir yang dilaporkan mesin |
| `galat` | Pesan galat yang dapat dibaca pengguna. Kosong bila tidak ada |
| `sisa_detik` | Sisa waktu sebelum hasil dihapus. Negatif berarti sudah lewat |
| `berkas` | Daftar berkas hasil, terurut. Bila hasil lebih dari satu, ada satu entri ZIP tambahan |

Tautan unduhan menyertakan `token` yang sesuai dengan `token_unduh` pekerjaan. Token ini memungkinkan unduhan berhasil selama masa simpan berlaku, meski sesi pengguna sudah berakhir. Token tidak dapat dipakai untuk membuka halaman status.

### `GET /pekerjaan/<id>/status/`

Mengembalikan potongan HTML, bukan JSON. Dipakai oleh HTMX dengan `hx-get` dan `hx-trigger="every 2s"`. Menyertakan header `HX-Trigger` bernilai `pekerjaan-berjalan` atau `pekerjaan-selesai` sehingga halaman induk dapat bereaksi tanpa memeriksa isi.

---

## 5. Unduhan

### `GET /pekerjaan/<id>/unduh/<id-berkas>/`

Mengembalikan berkas biner dengan header `Content-Disposition: attachment` dan nama asli berkas.

Izin diberikan bila salah satu terpenuhi:

- pengguna yang meminta adalah pemilik pekerjaan
- kunci tamu pada sesi cocok dengan `kunci_tamu` pekerjaan
- parameter `?token=` sama dengan `token_unduh` pekerjaan

Bila masa simpan sudah berakhir, pengguna dialihkan ke halaman status dengan pesan bahwa berkas telah dihapus. Bila berkas fisiknya hilang dari disk, pengguna juga dialihkan dengan pesan galat, bukan menerima halaman 500.

---

## 6. Pembaca Dokumen

### `GET /pembaca/<id-berkas>/teks.json`

```json
{
  "berkas": "laporan.pdf",
  "halaman": [
    { "nomor": 1, "teks": "Laporan Keuangan Tahunan 2026" },
    { "nomor": 2, "teks": "Ringkasan Eksekutif" }
  ]
}
```

Bila dokumen tidak memiliki lapisan teks, setiap `teks` bernilai string kosong. Pencarian pada antarmuka dilakukan di sisi klien terhadap data ini, bukan melalui permintaan terpisah per kata kunci. Untuk dokumen sangat besar, muatan ini dapat mencapai beberapa megabita, sehingga pembaca memuatnya sekali di awal.

### `GET /pembaca/<id-berkas>/info.json`

```json
{
  "nama": "laporan.pdf",
  "jumlah_halaman": 24,
  "ukuran_byte": 1843200,
  "terenkripsi": false,
  "lebar_poin": 595.28,
  "tinggi_poin": 841.89,
  "orientasi": "potret",
  "metadata": {
    "judul": "Laporan Keuangan Tahunan",
    "penulis": "Muhammad Arif Triyana",
    "subjek": "Keuangan",
    "pembuat": "Writer",
    "produsen": "LibreOffice"
  }
}
```

`orientasi` bernilai `potret` bila lebar tidak lebih besar dari tinggi, dan `lanskap` bila sebaliknya. Ukuran dinyatakan dalam poin, satuan standar PDF, di mana satu inci sama dengan 72 poin.

### `GET /pembaca/<id-berkas>/halaman/<nomor>.png`

Mengembalikan satu halaman sebagai PNG pada resolusi `DPI_PRATINJAU`, bawaannya 110 DPI. `nomor` dimulai dari 1. Nomor di luar rentang mengembalikan 404.

Balasan menyertakan header `Cache-Control` sehingga peramban tidak meminta ulang halaman yang sama berkali-kali saat pengguna menggulir.

---

## 7. Statistik Dasbor

### `GET /dasbor/statistik.json`

Memerlukan sesi. Data yang dikembalikan hanya mencakup pekerjaan milik peminta: milik pengguna bila masuk, atau milik tamu dengan kunci sesi yang sama.

```json
{
  "per_status": [
    { "status": "selesai", "jumlah": 18 },
    { "status": "gagal", "jumlah": 2 }
  ],
  "per_alat": [
    { "nama_alat": "Gabungkan PDF", "jumlah": 7 },
    { "nama_alat": "Kompres PDF", "jumlah": 5 }
  ],
  "per_kategori": [
    { "kategori_alat": "atur", "jumlah": 9 },
    { "kategori_alat": "optimasi", "jumlah": 5 }
  ],
  "per_hari": [
    { "tanggal": "2026-12-01", "jumlah": 3 },
    { "tanggal": "2026-12-02", "jumlah": 5 }
  ]
}
```

`per_alat` dibatasi sepuluh teratas. `per_hari` mencakup empat belas hari terakhir.

---

## 8. Mengirim Pekerjaan

### `POST /alat/<kode>/`

Ini bukan titik akhir JSON. Balasannya berupa pengalihan 302 ke halaman status, atau halaman alat dengan pesan galat bila validasi gagal.

Bidang formulir:

| Bidang | Wajib | Keterangan |
| --- | --- | --- |
| `berkas` | ya | Satu atau lebih berkas. Nama bidang diulang untuk setiap berkas |
| `csrfmiddlewaretoken` | ya | Token CSRF |
| parameter alat | tergantung | Nama bidang sama dengan nama parameter pada registri |

Contoh dengan `curl`:

```bash
curl -i -X POST http://localhost:8000/alat/gabung-pdf/ \
  -b kuki.txt -c kuki.txt \
  -F "csrfmiddlewaretoken=$(grep csrftoken kuki.txt | awk '{print $7}')" \
  -F "berkas=@dokumen-a.pdf" \
  -F "berkas=@dokumen-b.pdf" \
  -F "urutan_output=nama"
```

Karena autentikasi berbasis sesi dan CSRF, penggunaan melalui `curl` memerlukan pengambilan kuki terlebih dahulu dari `GET /alat/gabung-pdf/`.

Kegagalan validasi mengembalikan halaman alat dengan kode 200 dan daftar pesan galat pada konteks templat. Ini mengikuti pola formulir Django biasa, bukan pola API yang mengembalikan 400 beserta JSON.

---

## 9. Penyunting dan Ruang Kerja

Titik akhir ini menerima formulir dan mengalihkan, bukan mengembalikan JSON.

### `POST /penyunting/<id-berkas>/terapkan/`

Menerima daftar suntingan berupa JSON pada bidang `suntingan`. Sistem membuat pekerjaan baru dengan alat `tambah-teks`, `tambah-gambar`, atau `tambah-bentuk` sesuai jenis suntingan, lalu mengalihkan ke halaman status pekerjaan tersebut.

### `POST /ruang-kerja/simpan/<id-berkas>/`

Menyimpan berkas hasil ke ruang kerja pengguna. Bila berkas sudah tersimpan, permintaan ini tidak membuat entri ganda, melainkan memperbarui `diperbarui_pada`. Balasannya berupa pengalihan kembali ke halaman asal.

### `POST /ruang-kerja/<id>/favorit/`

Membalik nilai `favorit`. Balasannya berupa pengalihan, bukan JSON.

---

## 10. Contoh Pemakaian untuk Pemantauan

Skrip sederhana untuk memeriksa kesehatan setiap menit:

```bash
#!/usr/bin/env bash
set -euo pipefail

balasan=$(curl -s -o /dev/null -w "%{http_code}" https://dokuvia.example.com/kesehatan/)

if [ "$balasan" != "200" ]; then
  echo "Dokuvia tidak sehat, kode $balasan"
  curl -s https://dokuvia.example.com/kesehatan/ | head -c 2000
  exit 1
fi

echo "Dokuvia sehat"
```

Pemeriksaan yang lebih teliti, memisahkan komponen:

```bash
curl -s https://dokuvia.example.com/kesehatan/ \
  | python -c "import json,sys; d=json.load(sys.stdin); print(json.dumps({k:v['status'] for k,v in d['pemeriksaan'].items() if isinstance(v,dict) and 'status' in v}, indent=2))"
```

---

## 11. Yang Tidak Tersedia

Perlu dinyatakan terus terang agar tidak menimbulkan harapan yang salah:

- Tidak ada API dengan token akses untuk integrasi pihak ketiga.
- Tidak ada titik akhir untuk membuat pengguna secara terprogram. Gunakan `manage.py createsuperuser` atau panel admin.
- Tidak ada webhook untuk memberi tahu sistem lain ketika pekerjaan selesai. Pola yang tersedia adalah pengambilan status secara berkala.
- Tidak ada API untuk mengunggah berkas tanpa sesi. Setiap unggahan memerlukan kuki sesi dan token CSRF.
- Tidak ada pembatasan laju per akun. Pembatasan dilakukan per alamat IP.

---

## 12. Bacaan Lanjutan

- [Arsitektur Sistem](ARSITEKTUR_SISTEM.md) untuk alur di balik titik akhir ini
- [Dokumentasi Keamanan](DOKUMENTASI_KEAMANAN.md) untuk CSRF, CSP, dan pembatasan laju
- [Dokumentasi Basis Data](DOKUMENTASI_BASIS_DATA.md) untuk bentuk data yang dikembalikan
