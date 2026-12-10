"""
Tampilan autentikasi dan pengaturan akun.
"""

from __future__ import annotations

import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from aplikasi.akun.forms import (
    FormulirAturUlangSandi,
    FormulirDaftar,
    FormulirHapusAkun,
    FormulirLupaSandi,
    FormulirMasuk,
    FormulirProfil,
    FormulirUbahSandi,
)
from aplikasi.akun.models import (
    Pengguna,
    SesiPengguna,
    TokenAturUlangSandi,
    TokenVerifikasiSurel,
)
from aplikasi.akun.surel import (
    kirim_tautan_atur_ulang,
    kirim_verifikasi_surel,
    mode_surel,
)
from aplikasi.inti.models import CatatanAudit
from aplikasi.riwayat.models import JenisAktivitas, RiwayatAktivitas

pencatat = logging.getLogger("dokuvia.akun")


def _alamat_klien(request) -> str | None:
    """Mengambil alamat IP klien dari permintaan."""
    diteruskan = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if diteruskan:
        return diteruskan.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def _catat_audit(request, jenis: str, keterangan: str, pengguna=None, data: dict | None = None):
    """Mencatat peristiwa keamanan pada catatan audit."""
    try:
        CatatanAudit.objects.create(
            pengguna=pengguna if pengguna is not None and getattr(pengguna, "pk", None) else None,
            jenis_aksi=jenis,
            keterangan=keterangan[:500],
            alamat_ip=_alamat_klien(request),
            agen_pengguna=request.META.get("HTTP_USER_AGENT", "")[:300],
            data=data or {},
        )
    except Exception:  # noqa: BLE001 - audit tidak boleh menggagalkan alur utama
        pencatat.exception("Gagal menulis catatan audit.")


def _catat_sesi(request, pengguna) -> None:
    """Mencatat sesi aktif pengguna setelah berhasil masuk."""
    try:
        if not request.session.session_key:
            request.session.save()

        agen = request.META.get("HTTP_USER_AGENT", "")[:300]
        SesiPengguna.objects.update_or_create(
            kunci_sesi=request.session.session_key,
            defaults={
                "pengguna": pengguna,
                "alamat_ip": _alamat_klien(request),
                "agen_pengguna": agen,
                "perangkat": _nama_perangkat(agen),
            },
        )
    except Exception:  # noqa: BLE001
        pass


def _nama_perangkat(agen: str) -> str:
    """Menebak nama perangkat dari agen pengguna."""
    agen = agen.lower()

    sistem = "Perangkat tidak dikenal"
    if "windows" in agen:
        sistem = "Windows"
    elif "mac os" in agen or "macintosh" in agen:
        sistem = "macOS"
    elif "android" in agen:
        sistem = "Android"
    elif "iphone" in agen or "ipad" in agen:
        sistem = "iOS"
    elif "linux" in agen:
        sistem = "Linux"

    peramban = ""
    if "edg/" in agen:
        peramban = "Edge"
    elif "chrome/" in agen:
        peramban = "Chrome"
    elif "firefox/" in agen:
        peramban = "Firefox"
    elif "safari/" in agen:
        peramban = "Safari"

    return f"{peramban} di {sistem}".strip()


# ---------------------------------------------------------------------------
# Masuk dan keluar
# ---------------------------------------------------------------------------


def masuk(request):
    """Menampilkan dan memproses formulir masuk."""
    if request.user.is_authenticated:
        return redirect("dasbor:beranda")

    berikutnya = request.GET.get("berikutnya") or request.POST.get("berikutnya") or ""

    if request.method == "POST":
        formulir = FormulirMasuk(request, data=request.POST)

        if formulir.is_valid():
            pengguna = formulir.get_user()
            login(request, pengguna)

            if not formulir.cleaned_data.get("ingat_saya"):
                request.session.set_expiry(0)
            else:
                request.session.set_expiry(settings.SESSION_COOKIE_AGE)

            pengguna.catat_masuk()
            _catat_sesi(request, pengguna)
            _catat_audit(request, "masuk", "Pengguna berhasil masuk.", pengguna)

            RiwayatAktivitas.catat(
                pengguna=pengguna,
                jenis=JenisAktivitas.MASUK,
                keterangan="Masuk ke aplikasi",
                alamat_ip=_alamat_klien(request),
            )

            messages.success(request, f"Selamat datang kembali, {pengguna.get_short_name()}.")

            if berikutnya and berikutnya.startswith("/"):
                return redirect(berikutnya)
            return redirect("dasbor:beranda")

        _catat_audit(
            request,
            "masuk_gagal",
            "Percobaan masuk gagal.",
            data={"identitas": request.POST.get("identitas", "")[:120]},
        )
    else:
        formulir = FormulirMasuk(request)

    return render(
        request,
        "akun/masuk.html",
        {
            "formulir": formulir,
            "berikutnya": berikutnya,
            "judul_halaman": "Masuk",
            "deskripsi_meta": "Masuk ke ruang kerja Dokuvia untuk mengelola dokumen Anda.",
        },
    )


def daftar(request):
    """Menampilkan dan memproses formulir pendaftaran."""
    if request.user.is_authenticated:
        return redirect("dasbor:beranda")

    hasil_verifikasi = None

    if request.method == "POST":
        formulir = FormulirDaftar(request.POST)

        if formulir.is_valid():
            with transaction.atomic():
                pengguna = formulir.simpan()

            login(request, pengguna, backend="aplikasi.akun.backend.BackendSurelAtauNamaPengguna")
            _catat_sesi(request, pengguna)
            _catat_audit(request, "daftar", "Akun baru dibuat.", pengguna)

            RiwayatAktivitas.catat(
                pengguna=pengguna,
                jenis=JenisAktivitas.MASUK,
                keterangan="Akun dibuat",
                alamat_ip=_alamat_klien(request),
            )

            hasil_verifikasi = kirim_verifikasi_surel(request, pengguna)

            if hasil_verifikasi["terkirim"]:
                messages.success(
                    request,
                    "Akun berhasil dibuat. Kami mengirim tautan verifikasi ke surel Anda.",
                )
            else:
                messages.warning(request, hasil_verifikasi["pesan"])

            if hasil_verifikasi.get("tautan"):
                request.session["tautan_verifikasi_terakhir"] = hasil_verifikasi["tautan"]

            return redirect("dasbor:beranda")
    else:
        formulir = FormulirDaftar()

    return render(
        request,
        "akun/daftar.html",
        {
            "formulir": formulir,
            "judul_halaman": "Buat akun",
            "deskripsi_meta": (
                "Buat akun Dokuvia gratis untuk menyimpan riwayat pemrosesan dan "
                "mengelola dokumen dalam satu ruang kerja."
            ),
        },
    )


@require_POST
def keluar(request):
    """Mengeluarkan pengguna dari aplikasi."""
    pengguna = request.user

    if pengguna.is_authenticated:
        kunci = request.session.session_key
        if kunci:
            SesiPengguna.objects.filter(kunci_sesi=kunci).update(dicabut_pada=timezone.now())

        _catat_audit(request, "keluar", "Pengguna keluar dari aplikasi.", pengguna)

    logout(request)
    messages.info(request, "Anda sudah keluar dari akun.")
    return redirect("inti:beranda")


# ---------------------------------------------------------------------------
# Lupa sandi dan verifikasi surel
# ---------------------------------------------------------------------------


def lupa_sandi(request):
    """Menampilkan dan memproses permintaan atur ulang sandi."""
    hasil = None

    if request.method == "POST":
        formulir = FormulirLupaSandi(request.POST)

        if formulir.is_valid():
            surel = formulir.cleaned_data["surel"].strip().lower()
            pengguna = Pengguna.objects.filter(surel__iexact=surel, is_active=True).first()

            if pengguna is not None:
                hasil = kirim_tautan_atur_ulang(request, pengguna)
                _catat_audit(
                    request,
                    "atur_ulang_sandi",
                    "Permintaan atur ulang sandi dibuat.",
                    pengguna,
                )
            else:
                # Tetap tampilkan pesan yang sama agar keberadaan akun tidak bocor.
                hasil = {
                    "terkirim": True,
                    "mode": mode_surel(),
                    "tautan": None,
                    "pesan": (
                        "Bila alamat surel tersebut terdaftar, tautan atur ulang sandi "
                        "sudah dikirim. Periksa kotak masuk Anda."
                    ),
                }

            formulir = FormulirLupaSandi()
    else:
        formulir = FormulirLupaSandi()

    return render(
        request,
        "akun/lupa_sandi.html",
        {
            "formulir": formulir,
            "hasil": hasil,
            "judul_halaman": "Lupa sandi",
            "deskripsi_meta": "Atur ulang sandi akun Dokuvia Anda melalui tautan aman.",
        },
    )


def atur_ulang_sandi(request, token: str):
    """
    Menampilkan dan memproses penetapan sandi baru.

    Parameter:
        token: Token asli dari tautan surel.
    """
    sidik = TokenAturUlangSandi.sidik(token)
    catatan_token = TokenAturUlangSandi.objects.filter(sidik_token=sidik).select_related("pengguna").first()

    if catatan_token is None or not catatan_token.masih_berlaku:
        return render(
            request,
            "akun/tautan_kedaluwarsa.html",
            {
                "judul_halaman": "Tautan tidak berlaku",
                "pesan": (
                    "Tautan atur ulang sandi ini sudah kedaluwarsa atau pernah dipakai. "
                    "Minta tautan baru untuk melanjutkan."
                ),
            },
            status=400,
        )

    pengguna = catatan_token.pengguna

    if request.method == "POST":
        formulir = FormulirAturUlangSandi(request.POST, pengguna=pengguna)

        if formulir.is_valid():
            with transaction.atomic():
                pengguna.set_password(formulir.cleaned_data["sandi1"])
                pengguna.save(update_fields=["password"])
                catatan_token.tandai_digunakan()

            # Seluruh sesi lain dicabut agar tautan lama tidak dapat dipakai ulang.
            SesiPengguna.objects.filter(pengguna=pengguna, dicabut_pada__isnull=True).update(
                dicabut_pada=timezone.now()
            )

            _catat_audit(request, "atur_ulang_sandi", "Sandi berhasil diubah.", pengguna)
            messages.success(request, "Sandi berhasil diperbarui. Silakan masuk dengan sandi baru.")
            return redirect("akun:masuk")
    else:
        formulir = FormulirAturUlangSandi(pengguna=pengguna)

    return render(
        request,
        "akun/atur_ulang_sandi.html",
        {
            "formulir": formulir,
            "judul_halaman": "Atur ulang sandi",
            "deskripsi_meta": "Tetapkan sandi baru untuk akun Dokuvia Anda.",
            "nama_pengguna": pengguna.nama_tampilan,
        },
    )


def verifikasi_surel(request, token: str):
    """
    Memverifikasi alamat surel melalui token.

    Parameter:
        token: Token asli dari tautan verifikasi.
    """
    sidik = TokenAturUlangSandi.sidik(token)
    catatan = TokenVerifikasiSurel.objects.filter(sidik_token=sidik).select_related("pengguna").first()

    if catatan is None or not catatan.masih_berlaku:
        return render(
            request,
            "akun/tautan_kedaluwarsa.html",
            {
                "judul_halaman": "Tautan verifikasi tidak berlaku",
                "pesan": (
                    "Tautan verifikasi ini sudah kedaluwarsa atau pernah dipakai. "
                    "Masuk ke akun Anda lalu minta verifikasi baru."
                ),
            },
            status=400,
        )

    pengguna = catatan.pengguna
    pengguna.surel_terverifikasi = True
    pengguna.save(update_fields=["surel_terverifikasi"])

    catatan.digunakan_pada = timezone.now()
    catatan.save(update_fields=["digunakan_pada"])

    messages.success(request, "Alamat surel Anda berhasil diverifikasi.")

    if request.user.is_authenticated:
        return redirect("dasbor:beranda")
    return redirect("akun:masuk")


@login_required
@require_POST
def kirim_ulang_verifikasi(request):
    """Mengirim ulang tautan verifikasi surel."""
    if request.user.surel_terverifikasi:
        messages.info(request, "Alamat surel Anda sudah terverifikasi.")
        return redirect("akun:pengaturan_profil")

    hasil = kirim_verifikasi_surel(request, request.user)

    if hasil["terkirim"]:
        messages.success(request, hasil["pesan"])
    else:
        messages.error(request, hasil["pesan"])

    if hasil.get("tautan"):
        request.session["tautan_verifikasi_terakhir"] = hasil["tautan"]

    return redirect("akun:pengaturan_profil")


# ---------------------------------------------------------------------------
# Pengaturan akun
# ---------------------------------------------------------------------------


def _konteks_pengaturan(request, tab: str) -> dict:
    """Menyiapkan konteks bersama untuk halaman pengaturan."""
    return {
        "tab_aktif": tab,
        "profil": request.user.ambil_profil(),
        "judul_halaman": "Pengaturan akun",
        "deskripsi_meta": "Kelola profil, keamanan, tampilan, dan privasi akun Dokuvia Anda.",
    }


@login_required
def pengaturan_profil(request):
    """Menampilkan dan memproses penyuntingan profil."""
    profil = request.user.ambil_profil()

    if request.method == "POST":
        formulir = FormulirProfil(request.POST, request.FILES)

        if formulir.is_valid():
            data = formulir.cleaned_data
            pengguna = request.user
            pengguna.nama_lengkap = data["nama_lengkap"]
            pengguna.save(update_fields=["nama_lengkap"])

            profil.nama_tampilan = data.get("nama_tampilan", "")
            profil.institusi = data.get("institusi", "")
            profil.jabatan = data.get("jabatan", "")
            profil.nomor_telepon = data.get("nomor_telepon", "")
            profil.situs_web = data.get("situs_web", "")
            profil.zona_waktu = data.get("zona_waktu") or "Asia/Jakarta"

            if data.get("avatar"):
                profil.avatar = data["avatar"]

            profil.save()

            RiwayatAktivitas.catat(
                pengguna=request.user,
                jenis=JenisAktivitas.PENGATURAN,
                keterangan="Memperbarui profil",
                alamat_ip=_alamat_klien(request),
            )

            messages.success(request, "Profil berhasil diperbarui.")
            return redirect("akun:pengaturan_profil")
    else:
        formulir = FormulirProfil(
            initial={
                "nama_lengkap": request.user.nama_lengkap,
                "nama_tampilan": profil.nama_tampilan,
                "institusi": profil.institusi,
                "jabatan": profil.jabatan,
                "nomor_telepon": profil.nomor_telepon,
                "situs_web": profil.situs_web,
                "zona_waktu": profil.zona_waktu,
            }
        )

    konteks = _konteks_pengaturan(request, "profil")
    konteks.update(
        {
            "formulir": formulir,
            "tautan_verifikasi": request.session.pop("tautan_verifikasi_terakhir", None),
        }
    )
    return render(request, "akun/pengaturan_profil.html", konteks)


@login_required
def pengaturan_sandi(request):
    """Menampilkan dan memproses perubahan sandi."""
    if request.method == "POST":
        formulir = FormulirUbahSandi(request.POST, pengguna=request.user)

        if formulir.is_valid():
            request.user.set_password(formulir.cleaned_data["sandi_baru"])
            request.user.save(update_fields=["password"])
            update_session_auth_hash(request, request.user)

            _catat_audit(request, "ubah_sandi", "Sandi diubah dari halaman pengaturan.", request.user)
            messages.success(request, "Sandi berhasil diubah.")
            return redirect("akun:pengaturan_sandi")
    else:
        formulir = FormulirUbahSandi(pengguna=request.user)

    konteks = _konteks_pengaturan(request, "sandi")
    konteks["formulir"] = formulir
    return render(request, "akun/pengaturan_sandi.html", konteks)


@login_required
def pengaturan_tampilan(request):
    """Menampilkan dan memproses preferensi tampilan."""
    profil = request.user.ambil_profil()

    if request.method == "POST":
        tema = request.POST.get("tema", "sistem")
        bahasa = request.POST.get("bahasa", "id")

        if tema not in {"terang", "gelap", "sistem"}:
            tema = "sistem"
        if bahasa not in {"id", "en"}:
            bahasa = "id"

        request.user.tema = tema
        request.user.bahasa = bahasa
        request.user.save(update_fields=["tema", "bahasa"])

        request.session["tema"] = tema
        request.session["django_language"] = bahasa

        messages.success(request, "Preferensi tampilan disimpan.")
        return redirect("akun:pengaturan_tampilan")

    konteks = _konteks_pengaturan(request, "tampilan")
    konteks["profil"] = profil
    return render(request, "akun/pengaturan_tampilan.html", konteks)


@login_required
def pengaturan_keamanan(request):
    """Menampilkan daftar sesi aktif dan opsi pencabutan."""
    sesi = SesiPengguna.objects.filter(
        pengguna=request.user, dicabut_pada__isnull=True
    ).order_by("-terakhir_aktif")

    konteks = _konteks_pengaturan(request, "keamanan")
    konteks.update(
        {
            "daftar_sesi": sesi,
            "kunci_sesi_ini": request.session.session_key,
            "mode_surel": mode_surel(),
        }
    )
    return render(request, "akun/pengaturan_keamanan.html", konteks)


@login_required
@require_POST
def cabut_sesi(request, sesi_id: int):
    """
    Mencabut satu sesi pengguna.

    Parameter:
        sesi_id: ID rekaman sesi yang akan dicabut.
    """
    sesi = SesiPengguna.objects.filter(pk=sesi_id, pengguna=request.user).first()

    if sesi is None:
        raise Http404("Sesi tidak ditemukan.")

    sesi.dicabut_pada = timezone.now()
    sesi.save(update_fields=["dicabut_pada"])

    if sesi.kunci_sesi == request.session.session_key:
        logout(request)
        messages.info(request, "Sesi ini sudah diakhiri.")
        return redirect("akun:masuk")

    messages.success(request, "Sesi berhasil dicabut.")
    return redirect("akun:pengaturan_keamanan")


@login_required
def pengaturan_privasi(request):
    """Menampilkan pengaturan retensi data dan opsi hapus akun."""
    profil = request.user.ambil_profil()

    if request.method == "POST":
        aksi = request.POST.get("aksi", "simpan")

        if aksi == "simpan":
            profil.simpan_riwayat = request.POST.get("simpan_riwayat") == "on"
            profil.notifikasi_surel = request.POST.get("notifikasi_surel") == "on"

            try:
                jam = int(request.POST.get("masa_simpan_hasil_jam", profil.masa_simpan_hasil_jam))
            except (TypeError, ValueError):
                jam = profil.masa_simpan_hasil_jam

            profil.masa_simpan_hasil_jam = max(1, min(720, jam))
            profil.save()

            messages.success(request, "Pengaturan privasi disimpan.")
            return redirect("akun:pengaturan_privasi")

    konteks = _konteks_pengaturan(request, "privasi")
    konteks.update(
        {
            "formulir_hapus": FormulirHapusAkun(pengguna=request.user),
            "masa_simpan_menit": settings.MASA_SIMPAN_DOKUMEN_MENIT,
        }
    )
    return render(request, "akun/pengaturan_privasi.html", konteks)


@login_required
@require_POST
def hapus_akun(request):
    """Menghapus akun pengguna beserta seluruh berkasnya."""
    formulir = FormulirHapusAkun(request.POST, pengguna=request.user)

    if not formulir.is_valid():
        konteks = _konteks_pengaturan(request, "privasi")
        konteks["formulir_hapus"] = formulir
        konteks["masa_simpan_menit"] = settings.MASA_SIMPAN_DOKUMEN_MENIT
        messages.error(request, "Konfirmasi belum lengkap. Periksa kembali isian Anda.")
        return render(request, "akun/pengaturan_privasi.html", konteks, status=400)

    pengguna = request.user

    from aplikasi.pemrosesan.penyimpanan import hapus_berkas_pekerjaan

    for pekerjaan in pengguna.pekerjaan.all():
        hapus_berkas_pekerjaan(pekerjaan)

    _catat_audit(request, "hapus_akun", "Akun dihapus oleh pemiliknya.", pengguna)

    logout(request)
    pengguna.delete()

    messages.success(request, "Akun Anda sudah dihapus beserta seluruh dokumen terkait.")
    return redirect("inti:beranda")
