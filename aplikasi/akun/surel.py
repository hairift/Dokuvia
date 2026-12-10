"""
Pengiriman surel transaksional Dokuvia.

Modul ini tidak pernah mengklaim surel terkirim bila konfigurasi SMTP
belum lengkap. Pada mode pengembangan, tautan ditampilkan pada konsol
server dan dapat ditampilkan langsung di halaman untuk memudahkan uji.
"""

from __future__ import annotations

import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from aplikasi.akun.models import TokenAturUlangSandi, TokenVerifikasiSurel

pencatat = logging.getLogger("dokuvia.surel")

MODE_KONSOL = "konsol"
MODE_SMTP = "smtp"
MODE_TIDAK_TERKONFIGURASI = "tidak_terkonfigurasi"


def mode_surel() -> str:
    """
    Menentukan mode pengiriman surel yang aktif.

    Hasil:
        "konsol", "smtp", atau "tidak_terkonfigurasi".
    """
    backend = settings.EMAIL_BACKEND or ""

    if "console" in backend or "locmem" in backend or "file" in backend:
        return MODE_KONSOL

    if "smtp" in backend:
        if not settings.EMAIL_HOST:
            return MODE_TIDAK_TERKONFIGURASI
        return MODE_SMTP

    return MODE_TIDAK_TERKONFIGURASI


def _kirim(judul: str, penerima: str, teks: str, html: str) -> bool:
    """
    Mengirim surel melalui backend yang dikonfigurasi.

    Parameter:
        judul: Subjek surel.
        penerima: Alamat tujuan.
        teks: Isi versi teks biasa.
        html: Isi versi HTML.

    Hasil:
        True bila backend melaporkan pengiriman berhasil.
    """
    try:
        pesan = EmailMultiAlternatives(
            subject=judul,
            body=teks,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[penerima],
        )
        pesan.attach_alternative(html, "text/html")
        terkirim = pesan.send(fail_silently=False)
        return bool(terkirim)
    except Exception as galat:  # noqa: BLE001 - kegagalan SMTP tidak boleh memutus alur
        pencatat.warning("Pengiriman surel gagal: %s", type(galat).__name__)
        return False


def kirim_tautan_atur_ulang(request, pengguna) -> dict:
    """
    Mengirim tautan atur ulang sandi kepada pengguna.

    Parameter:
        request: Permintaan HTTP untuk menyusun alamat absolut.
        pengguna: Pengguna pemilik akun.

    Hasil:
        Kamus berisi status pengiriman, mode, dan tautan (bila mode konsol).
    """
    token, token_asli = TokenAturUlangSandi.terbitkan(
        pengguna, alamat_ip=_alamat_klien(request)
    )

    jalur = reverse("akun:atur_ulang_sandi", args=[token_asli])
    tautan = request.build_absolute_uri(jalur)

    mode = mode_surel()
    konteks = {
        "nama": pengguna.nama_tampilan,
        "tautan": tautan,
        "masa_berlaku_menit": settings.MASA_BERLAKU_ATUR_ULANG_SANDI // 60,
        "nama_aplikasi": settings.DOKUVIA_NAMA,
    }

    if mode == MODE_TIDAK_TERKONFIGURASI:
        pencatat.warning(
            "Surel atur ulang sandi tidak dikirim karena SMTP belum dikonfigurasi."
        )
        return {
            "terkirim": False,
            "mode": mode,
            "tautan": None,
            "pesan": (
                "Server surel belum dikonfigurasi sehingga tautan atur ulang tidak dapat dikirim. "
                "Hubungi administrator atau atur variabel DJANGO_EMAIL_HOST."
            ),
        }

    teks = render_to_string("surel/atur_ulang_sandi.txt", konteks)
    html = render_to_string("surel/atur_ulang_sandi.html", konteks)

    berhasil = _kirim(
        f"Atur ulang sandi {settings.DOKUVIA_NAMA}",
        pengguna.surel,
        teks,
        html,
    )

    if not berhasil:
        return {
            "terkirim": False,
            "mode": mode,
            "tautan": None,
            "pesan": (
                "Surel gagal dikirim. Periksa konfigurasi SMTP lalu coba lagi."
            ),
        }

    return {
        "terkirim": True,
        "mode": mode,
        "tautan": tautan if mode == MODE_KONSOL else None,
        "pesan": (
            "Tautan atur ulang sandi sudah dibuat. Karena server berjalan pada mode "
            "pengembangan, tautan ditampilkan di bawah alih-alih dikirim melalui surel."
            if mode == MODE_KONSOL
            else "Tautan atur ulang sandi sudah dikirim ke alamat surel Anda."
        ),
    }


def kirim_verifikasi_surel(request, pengguna) -> dict:
    """
    Mengirim tautan verifikasi alamat surel.

    Parameter:
        request: Permintaan HTTP untuk menyusun alamat absolut.
        pengguna: Pengguna yang akan diverifikasi.

    Hasil:
        Kamus berisi status pengiriman dan tautan bila mode konsol.
    """
    token, token_asli = TokenVerifikasiSurel.terbitkan(pengguna)
    jalur = reverse("akun:verifikasi_surel", args=[token_asli])
    tautan = request.build_absolute_uri(jalur)

    mode = mode_surel()
    konteks = {
        "nama": pengguna.nama_tampilan,
        "tautan": tautan,
        "nama_aplikasi": settings.DOKUVIA_NAMA,
    }

    if mode == MODE_TIDAK_TERKONFIGURASI:
        return {
            "terkirim": False,
            "mode": mode,
            "tautan": None,
            "pesan": "Server surel belum dikonfigurasi sehingga verifikasi tidak dapat dikirim.",
        }

    teks = render_to_string("surel/verifikasi_surel.txt", konteks)
    html = render_to_string("surel/verifikasi_surel.html", konteks)

    berhasil = _kirim(
        f"Verifikasi alamat surel {settings.DOKUVIA_NAMA}",
        pengguna.surel,
        teks,
        html,
    )

    return {
        "terkirim": berhasil,
        "mode": mode,
        "tautan": tautan if mode == MODE_KONSOL and berhasil else None,
        "pesan": (
            "Tautan verifikasi dibuat dan dicetak pada konsol server."
            if mode == MODE_KONSOL and berhasil
            else (
                "Tautan verifikasi sudah dikirim ke surel Anda."
                if berhasil
                else "Verifikasi gagal dikirim. Coba lagi beberapa saat lagi."
            )
        ),
    }


def _alamat_klien(request) -> str | None:
    """Mengambil alamat IP klien dari permintaan."""
    diteruskan = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if diteruskan:
        return diteruskan.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def ringkas_waktu(nilai) -> str:
    """Menyusun waktu dalam format ringkas untuk badan surel."""
    if not nilai:
        return "-"
    lokal = timezone.localtime(nilai)
    return lokal.strftime("%d/%m/%Y %H:%M")
