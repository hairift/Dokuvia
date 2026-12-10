# Panduan Deployment

Dokumen ini menjelaskan cara membawa Dokuvia dari mesin pengembangan ke server produksi. Ada dua jalur: Docker Compose untuk kesederhanaan, dan pemasangan manual untuk kendali penuh.

Sebelum memulai, selesaikan [Panduan Instalasi](PANDUAN_INSTALASI.md) agar aplikasi sudah berjalan di mesin lokal.

---

## 1. Yang Harus Disiapkan

| Kebutuhan | Keterangan |
| --- | --- |
| Server | Minimal 2 vCPU, 4 GB RAM, 40 GB disk |
| Sistem operasi | Debian 12, Ubuntu 22.04 atau lebih baru |
| Domain | Sudah diarahkan ke alamat IP server |
| Sertifikat TLS | Let's Encrypt atau sertifikat berbayar |
| PostgreSQL | 14 atau lebih baru |
| Redis | 6 atau lebih baru, untuk antrean dan cache |
| LibreOffice | Untuk konversi dokumen kantor |
| Tesseract | Untuk OCR, beserta data bahasa Indonesia dan Inggris |

RAM 4 GB adalah batas bawah yang wajar. Pemrosesan PDF besar dan konversi LibreOffice masing-masing dapat memakai beberapa ratus megabita. Bila akan melayani banyak pengguna bersamaan, sediakan 8 GB.

Ruang disk perlu memperhitungkan dokumen pengguna. Dengan masa simpan dua jam dan batas 200 MB per permintaan, satu pengguna aktif dapat menempati beberapa gigabita. Pantau pemakaian dan sesuaikan masa simpan bila perlu.

---

## 2. Jalur Docker Compose

### 2.1 Menyiapkan berkas

```bash
git clone https://github.com/hairift/Dokuvia.git
cd Dokuvia
cp .env.example .env
```

Sunting `.env`. Nilai yang wajib diisi untuk produksi:

```
DJANGO_SECRET_KEY=<nilai-acak-minimal-50-karakter>
DJANGO_DEBUG=false
DJANGO_ALLOWED_HOSTS=dokuvia.example.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://dokuvia.example.com

POSTGRES_DB=dokuvia
POSTGRES_USER=dokuvia
POSTGRES_PASSWORD=<sandi-kuat>
POSTGRES_HOST=basis_data

DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
DJANGO_EMAIL_HOST=smtp.contoh.id
DJANGO_EMAIL_PORT=587
DJANGO_EMAIL_USER=notifikasi@dokuvia.example.com
DJANGO_EMAIL_PASSWORD=<sandi-smtp>
DJANGO_EMAIL_USE_TLS=true
DJANGO_DEFAULT_FROM_EMAIL=Dokuvia <notifikasi@dokuvia.example.com>
```

Membuat kunci rahasia:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Jangan pakai nilai contoh. Jangan commit berkas `.env`.

### 2.2 Membangun dan menjalankan

```bash
docker compose up --build -d
```

Yang terjadi:

1. Tahap pertama Dockerfile membangun CSS Tailwind pada citra Node.
2. Tahap kedua memasang LibreOffice, Tesseract dengan data bahasa Indonesia dan Inggris, serta dependensi Python.
3. Kontainer `aplikasi` menunggu PostgreSQL siap, menjalankan migrasi, mengumpulkan aset statis, lalu menjalankan Gunicorn.
4. Kontainer `pekerja` menjalankan pekerja Celery.
5. Kontainer `penjadwal` menjalankan tugas berkala.
6. Kontainer `nginx` meneruskan permintaan ke aplikasi.

Memeriksa status:

```bash
docker compose ps
docker compose logs -f aplikasi
```

Membuat akun administrator:

```bash
docker compose exec aplikasi python manage.py createsuperuser
```

Memeriksa kesehatan:

```bash
curl -s http://localhost/kesehatan/ | python -m json.tool
```

### 2.3 Catatan penting tentang TLS

Konfigurasi Compose bawaan hanya membuka port 80 tanpa TLS. Karena itu, `DOKUVIA_PAKSA_HTTPS` disetel `false` pada `docker-compose.yml` agar tidak terjadi pengalihan berulang.

Untuk penyebaran nyata, gunakan `deployment/nginx-dokuvia-tls.conf` sebagai ganti `deployment/nginx-dokuvia.conf`:

1. Letakkan sertifikat pada `deployment/sertifikat/fullchain.pem` dan `deployment/sertifikat/privkey.pem`.
2. Ganti `dokuvia.example.com` dengan domain sebenarnya.
3. Ubah volume Nginx pada `docker-compose.yml` agar menunjuk berkas TLS.
4. Tambahkan volume sertifikat dan buka port 443.
5. Hapus `DOKUVIA_PAKSA_HTTPS: "false"` dari layanan `aplikasi`.

Contoh perubahan pada layanan Nginx:

```yaml
  nginx:
    image: nginx:1.27-alpine
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./deployment/nginx-dokuvia-tls.conf:/etc/nginx/conf.d/default.conf:ro
      - ./deployment/proksi-umum.conf:/etc/nginx/conf.d/proksi-umum.conf:ro
      - ./deployment/sertifikat:/etc/nginx/sertifikat:ro
      - media_dokuvia:/var/www/media:ro
```

Setelah TLS aktif, pastikan `DJANGO_CSRF_TRUSTED_ORIGINS` memakai skema `https://`.

### 2.4 Memperbarui

```bash
git pull
docker compose build
docker compose up -d
```

Migrasi berjalan otomatis melalui `deployment/masuk.sh` pada setiap kali kontainer aplikasi dimulai.

Cadangkan basis data sebelum memperbarui:

```bash
docker compose exec basis_data pg_dump -U dokuvia -Fc dokuvia > cadangan-$(date +%F).dump
```

### 2.5 Melihat log

```bash
docker compose logs -f aplikasi
docker compose logs -f pekerja
docker compose logs --tail 100 nginx
```

---

## 3. Jalur Pemasangan Manual

Jalur ini dipakai bila tidak menginginkan Docker, atau bila server sudah memiliki tumpukan Python sendiri.

### 3.1 Memasang paket sistem

Debian atau Ubuntu:

```bash
sudo apt update
sudo apt install -y \
  python3.13 python3.13-venv python3-pip \
  postgresql postgresql-contrib \
  redis-server \
  nginx \
  libreoffice-writer libreoffice-calc libreoffice-impress \
  tesseract-ocr tesseract-ocr-ind tesseract-ocr-eng \
  nodejs npm \
  git curl
```

### 3.2 Menyiapkan pengguna layanan

Jangan jalankan aplikasi sebagai root.

```bash
sudo useradd --system --create-home --shell /bin/bash dokuvia
sudo mkdir -p /srv/dokuvia /var/log/dokuvia
sudo chown -R dokuvia:dokuvia /srv/dokuvia /var/log/dokuvia
```

### 3.3 Mengambil kode dan dependensi

```bash
sudo -u dokuvia -H bash
cd /srv/dokuvia
git clone https://github.com/hairift/Dokuvia.git .
python3.13 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt gunicorn==23.0.0
npm ci
npm run build:css
exit
```

### 3.4 Menyiapkan basis data

```bash
sudo -u postgres psql
```

```sql
CREATE DATABASE dokuvia WITH ENCODING 'UTF8' TEMPLATE template0;
CREATE USER dokuvia WITH PASSWORD 'ganti-sandi-ini';
ALTER ROLE dokuvia SET client_encoding TO 'utf8';
ALTER ROLE dokuvia SET default_transaction_isolation TO 'read committed';
ALTER ROLE dokuvia SET timezone TO 'Asia/Jakarta';
GRANT ALL PRIVILEGES ON DATABASE dokuvia TO dokuvia;
ALTER USER dokuvia CREATEDB;
\q
```

### 3.5 Berkas lingkungan

```bash
sudo -u dokuvia cp /srv/dokuvia/.env.example /srv/dokuvia/.env
sudo -u dokuvia chmod 600 /srv/dokuvia/.env
sudo -u dokuvia nano /srv/dokuvia/.env
```

Isi mengikuti contoh pada bagian 2.1, dengan penyesuaian:

```
DJANGO_SETTINGS_MODULE=konfigurasi.pengaturan.produksi
POSTGRES_HOST=localhost
DOKUVIA_MEDIA_ROOT=/srv/dokuvia/media
DOKUVIA_BERKAS_LOG=/var/log/dokuvia/dokuvia.log
DOKUVIA_MODE_ANTREAN=seleri
DOKUVIA_GUNAKAN_REDIS_CACHE=true
```

### 3.6 Menjalankan migrasi dan mengumpulkan aset

```bash
sudo -u dokuvia -H bash -c '
  cd /srv/dokuvia
  export $(grep -v "^#" .env | xargs)
  .venv/bin/python manage.py migrate
  .venv/bin/python manage.py collectstatic --noinput
  .venv/bin/python manage.py createsuperuser
  .venv/bin/python manage.py periksa_mesin
'
```

Periksa keluaran `periksa_mesin`. Semua komponen yang dibutuhkan harus berstatus tersedia.

### 3.7 Layanan systemd

Buat `/etc/systemd/system/dokuvia.service`:

```ini
[Unit]
Description=Dokuvia aplikasi web
After=network.target postgresql.service redis-server.service
Requires=postgresql.service

[Service]
Type=notify
User=dokuvia
Group=dokuvia
WorkingDirectory=/srv/dokuvia
EnvironmentFile=/srv/dokuvia/.env
ExecStart=/srv/dokuvia/.venv/bin/gunicorn konfigurasi.wsgi:application \
    --bind unix:/run/dokuvia/gunicorn.sock \
    --workers 3 \
    --threads 2 \
    --timeout 120 \
    --access-logfile /var/log/dokuvia/akses.log \
    --error-logfile /var/log/dokuvia/galat.log
ExecReload=/bin/kill -s HUP $MAINPID
RuntimeDirectory=dokuvia
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Buat `/etc/systemd/system/dokuvia-pekerja.service`:

```ini
[Unit]
Description=Dokuvia pekerja Celery
After=network.target postgresql.service redis-server.service

[Service]
Type=simple
User=dokuvia
Group=dokuvia
WorkingDirectory=/srv/dokuvia
EnvironmentFile=/srv/dokuvia/.env
ExecStart=/srv/dokuvia/.venv/bin/celery -A konfigurasi worker --loglevel=info --concurrency=2
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Buat `/etc/systemd/system/dokuvia-penjadwal.service`:

```ini
[Unit]
Description=Dokuvia penjadwal tugas berkala
After=network.target redis-server.service

[Service]
Type=simple
User=dokuvia
Group=dokuvia
WorkingDirectory=/srv/dokuvia
EnvironmentFile=/srv/dokuvia/.env
ExecStart=/srv/dokuvia/.venv/bin/celery -A konfigurasi beat --loglevel=info
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Mengaktifkan:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now dokuvia dokuvia-pekerja dokuvia-penjadwal
sudo systemctl status dokuvia
```

### 3.8 Nginx

Salin konfigurasi TLS:

```bash
sudo cp /srv/dokuvia/deployment/nginx-dokuvia-tls.conf /etc/nginx/sites-available/dokuvia
sudo cp /srv/dokuvia/deployment/proksi-umum.conf /etc/nginx/snippets/proksi-umum.conf
```

Sesuaikan:

- `server_name` menjadi domain Anda
- `ssl_certificate` dan `ssl_certificate_key` ke jalur sertifikat
- `include /etc/nginx/conf.d/proksi-umum.conf` menjadi `include /etc/nginx/snippets/proksi-umum.conf`
- `proxy_pass http://dokuvia_aplikasi` menjadi `proxy_pass http://unix:/run/dokuvia/gunicorn.sock`

Karena pemasangan manual memakai soket Unix, ganti blok `upstream` menjadi:

```nginx
upstream dokuvia_aplikasi {
    server unix:/run/dokuvia/gunicorn.sock;
    keepalive 16;
}
```

Aktifkan:

```bash
sudo ln -s /etc/nginx/sites-available/dokuvia /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
```

### 3.9 Sertifikat Let's Encrypt

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d dokuvia.example.com
sudo systemctl status certbot.timer
```

Certbot memperbarui sertifikat otomatis. Pastikan timer aktif.

---

## 4. Pemeriksaan Setelah Deployment

Jalankan berurutan. Jangan lewati satu pun.

**1. Pemeriksaan konfigurasi Django**

```bash
DJANGO_SETTINGS_MODULE=konfigurasi.pengaturan.produksi .venv/bin/python manage.py check --deploy
```

Seluruh peringatan harus ditinjau. Peringatan yang muncul biasanya berkaitan dengan `SECRET_KEY` yang terlalu pendek atau `ALLOWED_HOSTS` yang kosong.

**2. Kesehatan aplikasi**

```bash
curl -s https://dokuvia.example.com/kesehatan/ | python -m json.tool
```

Harus berstatus `sehat` dengan kode 200.

**3. Header keamanan**

```bash
curl -sI https://dokuvia.example.com/ | grep -iE "content-security|strict-transport|x-content-type|referrer|permissions"
```

Seluruh header harus muncul.

**4. Pengalihan HTTP ke HTTPS**

```bash
curl -sI http://dokuvia.example.com/ | head -3
```

Harus menghasilkan `301` menuju `https://`.

**5. Surel**

```bash
.venv/bin/python manage.py shell -c "from django.core.mail import send_mail; print(send_mail('Uji Dokuvia', 'Konfigurasi surel berfungsi.', None, ['alamat-anda@contoh.id']))"
```

Harus mengembalikan `1` dan surel benar-benar diterima. Bila mengembalikan `0` atau melempar galat, periksa kredensial SMTP.

**6. Pemrosesan nyata**

Unggah satu PDF melalui antarmuka, jalankan alat Gabungkan PDF, dan pastikan hasilnya dapat diunduh dan dibuka. Ini menguji rantai lengkap: unggahan, antrean, mesin, penyimpanan, dan unduhan.

**7. Antrean**

```bash
.venv/bin/python manage.py shell -c "from konfigurasi.celery import app; print(app.control.inspect().ping())"
```

Harus menampilkan setidaknya satu pekerja yang menjawab.

**8. OCR**

Unggah PDF hasil pindaian, jalankan OCR PDF, dan pastikan teks yang dihasilkan masuk akal. Ini memastikan data bahasa Tesseract benar-benar terpasang.

**9. Konversi Office**

Unggah DOCX, jalankan Word ke PDF, dan pastikan hasilnya terbuka dengan tata letak yang wajar.

**10. Pembersihan**

```bash
.venv/bin/python manage.py bersihkan_pekerjaan --dry-run
```

Pastikan perintah berjalan tanpa galat.

---

## 5. Penyetelan Kinerja

### 5.1 Gunicorn

| Parameter | Saran | Alasan |
| --- | --- | --- |
| `--workers` | `2 x vCPU + 1` | Pola umum untuk aplikasi yang terikat I/O |
| `--threads` | `2` sampai `4` | Pemrosesan berjalan di luar proses web, jadi thread membantu untuk permintaan yang menunggu |
| `--timeout` | `120` | Harus lebih besar dari waktu tunggu Nginx untuk permintaan biasa |
| `--max-requests` | `1000` | Mendaur ulang pekerja untuk membatasi kebocoran memori |

Pemrosesan dokumen tidak berjalan di proses web ketika `DOKUVIA_MODE_ANTREAN=seleri`. Karena itu, jumlah pekerja web tidak perlu disesuaikan dengan beban pemrosesan.

### 5.2 Pekerja Celery

| Parameter | Saran |
| --- | --- |
| `--concurrency` | Jumlah vCPU, atau kurang bila konversi LibreOffice sering dipakai |
| `CELERY_WORKER_MAX_TASKS_PER_CHILD` | `40`, sudah disetel pada pengaturan |

LibreOffice memakai memori cukup besar per proses. Bila server memiliki 4 GB RAM dan konversi Office sering dipakai, turunkan `--concurrency` menjadi 2.

### 5.3 PostgreSQL

Setelan awal yang wajar untuk server 4 GB:

```
shared_buffers = 1GB
effective_cache_size = 3GB
maintenance_work_mem = 256MB
work_mem = 16MB
max_connections = 100
```

Sunting `/etc/postgresql/*/main/postgresql.conf` lalu jalankan ulang layanan.

`CONN_MAX_AGE` pada pengaturan Django bernilai 60 detik, sehingga koneksi dipakai ulang. Jumlah koneksi total adalah jumlah pekerja Gunicorn ditambah jumlah pekerja Celery.

### 5.4 Nginx

Nilai pada konfigurasi bawaan sudah memadai untuk beban sedang. Yang perlu diperhatikan:

- `client_max_body_size 220M` harus lebih besar dari `DOKUVIA_BATAS_TOTAL_UNGGAHAN`.
- `proxy_read_timeout 330s` harus lebih besar dari `DOKUVIA_BATAS_WAKTU_PEMROSESAN`.
- `limit_req_zone` pada Nginx adalah lapisan tambahan di atas pembatasan laju aplikasi.

---

## 6. Tugas Berkala

### 6.1 Melalui Celery

Dengan `DOKUVIA_MODE_ANTREAN=seleri`, tugas berikut berjalan otomatis:

| Tugas | Jadwal | Kegunaan |
| --- | --- | --- |
| `bersihkan_dokumen_kedaluwarsa` | Setiap 5 menit | Menghapus pekerjaan yang melewati masa simpan |
| `tandai_pekerjaan_macet` | Setiap 10 menit | Menandai pekerjaan yang berjalan lebih dari 30 menit sebagai gagal |

Tidak perlu cron tambahan.

### 6.2 Melalui cron

Bila tidak memakai Celery, jadwalkan sendiri:

```
0 * * * * cd /srv/dokuvia && .venv/bin/python manage.py bersihkan_pekerjaan >> /var/log/dokuvia/bersih.log 2>&1
*/10 * * * * cd /srv/dokuvia && .venv/bin/python manage.py shell -c "from aplikasi.pemrosesan.mesin import tandai_pekerjaan_macet; tandai_pekerjaan_macet()" >> /var/log/dokuvia/macet.log 2>&1
```

### 6.3 Cadangan

```
0 2 * * * cd /srv/dokuvia && pg_dump -U dokuvia -Fc dokuvia > /var/cadangan/dokuvia-$(date +\%F).dump
30 2 * * * cd /srv/dokuvia && tar -czf /var/cadangan/media-$(date +\%F).tar.gz media/
```

Simpan cadangan di luar server. Enkripsi sebelum dipindahkan. Uji pemulihan secara berkala.

---

## 7. Pemecahan Masalah Deployment

**Halaman menampilkan galat 502 Bad Gateway.** Gunicorn tidak berjalan atau soketnya tidak dapat diakses. Periksa `systemctl status dokuvia` dan `journalctl -u dokuvia -n 50`.

**Pengalihan berulang antara HTTP dan HTTPS.** `DOKUVIA_PAKSA_HTTPS` bernilai `true` tetapi proksi tidak mengirim `X-Forwarded-Proto: https`. Periksa `proxy_set_header X-Forwarded-Proto` pada konfigurasi Nginx.

**Galat 403 CSRF saat mengirim formulir.** `DJANGO_CSRF_TRUSTED_ORIGINS` belum memuat domain sebenarnya, atau skemanya salah. Nilainya harus `https://dokuvia.example.com`, bukan hanya `dokuvia.example.com`.

**Berkas statis tidak muncul.** `collectstatic` belum dijalankan, atau WhiteNoise tidak aktif. Periksa `STORAGES` pada pengaturan produksi dan jalankan `python manage.py collectstatic --noinput`.

**Unggahan gagal pada berkas besar.** `client_max_body_size` pada Nginx lebih kecil dari berkas. Nilai bawaannya 220 MB, sesuaikan bila batas aplikasi dinaikkan.

**Pemrosesan selalu gagal dengan "mesin tidak tersedia".** LibreOffice atau Tesseract tidak terpasang, atau tidak berada pada `PATH` pengguna layanan. Jalankan `periksa_mesin` sebagai pengguna `dokuvia`, bukan sebagai root. Jalur yang berbeda antara root dan pengguna layanan adalah penyebab yang sering terlewat.

**Pekerjaan menumpuk pada status menunggu.** Pekerja Celery tidak berjalan, atau tidak terhubung ke broker yang sama. Periksa `systemctl status dokuvia-pekerja` dan pastikan `DOKUVIA_CELERY_BROKER` sama pada layanan web dan pekerja.

**Ruang disk habis dengan cepat.** Periksa `du -sh media/*` dan jalankan `bersihkan_pekerjaan`. Bila tetap cepat habis, masa simpan terlalu panjang atau ada penyalahgunaan. Turunkan `DOKUVIA_MASA_SIMPAN_MENIT`.

**Surel tidak terkirim padahal konfigurasi terlihat benar.** Banyak penyedia SMTP memblokir koneksi dari alamat IP baru, atau mewajibkan verifikasi domain pengirim. Periksa log surel penyedia dan pastikan catatan SPF serta DKIM untuk domain pengirim sudah benar.

---

## 8. Daftar Periksa Akhir

- [ ] `DJANGO_DEBUG` bernilai `false`
- [ ] `DJANGO_SECRET_KEY` bernilai acak dan tidak ada pada repositori
- [ ] `DJANGO_ALLOWED_HOSTS` berisi domain sebenarnya
- [ ] `DJANGO_CSRF_TRUSTED_ORIGINS` memakai skema `https://`
- [ ] HTTPS aktif dengan sertifikat yang berlaku
- [ ] Pengalihan HTTP ke HTTPS berfungsi
- [ ] HSTS terpasang
- [ ] `DOKUVIA_PAKSA_HTTPS` bernilai `true`
- [ ] Surel benar-benar terkirim dan diterima
- [ ] `DOKUVIA_MODE_ANTREAN=seleri` dengan pekerja berjalan
- [ ] `DOKUVIA_GUNAKAN_REDIS_CACHE=true`
- [ ] Seluruh komponen `periksa_mesin` tersedia
- [ ] `check --deploy` bersih atau seluruh peringatannya dipahami
- [ ] Cadangan berjalan dan pernah diuji pemulihannya
- [ ] Log berputar dengan benar
- [ ] Pemantauan `/kesehatan/` aktif
- [ ] Akun administrator memakai sandi kuat
- [ ] Panel admin dibatasi atau dipindahkan jalurnya
- [ ] Masa simpan dokumen sesuai kebijakan Anda
- [ ] Direktori media ditinjau dari sisi keamanan (lihat [Dokumentasi Keamanan](DOKUMENTASI_KEAMANAN.md) bagian 8.2)

---

## 9. Bacaan Lanjutan

- [Panduan Instalasi](PANDUAN_INSTALASI.md) untuk pemasangan lokal
- [Panduan Administrator](PANDUAN_ADMINISTRATOR.md) untuk tugas harian setelah berjalan
- [Dokumentasi Keamanan](DOKUMENTASI_KEAMANAN.md) untuk daftar periksa keamanan lengkap
- [Arsitektur Sistem](ARSITEKTUR_SISTEM.md) untuk memahami peran setiap layanan
