"""
Perintah manajemen untuk membersihkan pekerjaan pemrosesan yang kedaluwarsa.

Perintah ini menghapus rekaman pekerjaan beserta berkas fisiknya setelah masa
simpan berakhir. Dijalankan berkala melalui penjadwal Celery atau cron.

Contoh pemakaian:
    python manage.py bersihkan_pekerjaan
    python manage.py bersihkan_pekerjaan --dry-run
    python manage.py bersihkan_pekerjaan --hari 3
"""

from __future__ import annotations

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from aplikasi.pemrosesan.models import PekerjaanPemrosesan, StatusPekerjaan
from aplikasi.pemrosesan.penyimpanan import hapus_berkas_pekerjaan

# Batas jumlah rekaman yang dihapus dalam satu kali jalan agar transaksi
# tidak terlalu panjang pada basis data yang besar.
UKURAN_BONGKAH = 200


class Command(BaseCommand):
    """Menghapus pekerjaan pemrosesan yang sudah melewati masa simpan."""

    help = "Menghapus pekerjaan pemrosesan kedaluwarsa beserta berkas fisiknya."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Tampilkan jumlah yang akan dihapus tanpa benar-benar menghapus.",
        )
        parser.add_argument(
            "--hari",
            type=int,
            default=0,
            help=(
                "Hapus juga pekerjaan yang lebih tua dari sejumlah hari tertentu, "
                "meskipun masa simpannya belum berakhir. Nilai 0 berarti hanya "
                "pekerjaan yang benar-benar kedaluwarsa."
            ),
        )

    def handle(self, *args, **opsi):
        sekarang = timezone.now()
        batas = sekarang

        if opsi["hari"] > 0:
            batas = min(batas, sekarang - timedelta(days=opsi["hari"]))

        kueri = PekerjaanPemrosesan.objects.filter(kedaluwarsa_pada__lte=batas)

        total = kueri.count()
        if total == 0:
            self.stdout.write(self.style.SUCCESS("Tidak ada pekerjaan yang perlu dibersihkan."))
            return

        if opsi["dry_run"]:
            self.stdout.write(
                self.style.WARNING(
                    f"Simulasi: {total} pekerjaan akan dihapus. "
                    "Jalankan tanpa --dry-run untuk benar-benar menghapus."
                )
            )
            return

        terhapus = 0
        berkas_terhapus = 0

        while True:
            bongkah = list(
                kueri.order_by("kedaluwarsa_pada").values_list("id", flat=True)[:UKURAN_BONGKAH]
            )
            if not bongkah:
                break

            for pekerjaan in PekerjaanPemrosesan.objects.filter(id__in=bongkah):
                berkas_terhapus += hapus_berkas_pekerjaan(pekerjaan)
                pekerjaan.delete()
                terhapus += 1

            self.stdout.write(f"Menghapus {terhapus} dari {total} pekerjaan...")

        # Bersihkan juga pekerjaan yang tertinggal pada status berjalan tanpa
        # hasil, karena prosesnya dihentikan sebelum selesai.
        macet = PekerjaanPemrosesan.objects.filter(
            status__in=[StatusPekerjaan.MENUNGGU, StatusPekerjaan.ANTREAN],
            dibuat_pada__lte=sekarang - timedelta(hours=24),
        )
        jumlah_macet = macet.count()
        if jumlah_macet:
            for pekerjaan in macet:
                hapus_berkas_pekerjaan(pekerjaan)
            macet.delete()

        self.stdout.write(
            self.style.SUCCESS(
                f"Selesai. {terhapus} pekerjaan dihapus beserta "
                f"{berkas_terhapus} berkas fisik."
                + (f" {jumlah_macet} pekerjaan macet dibersihkan." if jumlah_macet else "")
            )
        )
