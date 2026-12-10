"""
Pendaftaran model pada panel administrasi Django.
"""

from __future__ import annotations

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as AdminPenggunaDasar
from django.utils.html import format_html

from aplikasi.akun.models import (
    Pengguna,
    ProfilPengguna,
    SesiPengguna,
    TokenAturUlangSandi,
    TokenVerifikasiSurel,
)


class ProfilInline(admin.StackedInline):
    """Profil yang ditampilkan menyatu dengan halaman pengguna."""

    model = ProfilPengguna
    can_delete = False
    verbose_name = "profil"
    verbose_name_plural = "profil"


@admin.register(Pengguna)
class AdminPengguna(AdminPenggunaDasar):
    """Panel pengelolaan pengguna Dokuvia."""

    inlines = [ProfilInline]
    list_display = (
        "surel",
        "nama_pengguna",
        "nama_lengkap",
        "surel_terverifikasi",
        "is_active",
        "is_staff",
        "tanggal_gabung",
    )
    list_filter = ("is_active", "is_staff", "surel_terverifikasi", "bahasa", "tema")
    search_fields = ("surel", "nama_pengguna", "nama_lengkap")
    ordering = ("-tanggal_gabung",)
    readonly_fields = ("tanggal_gabung", "terakhir_masuk", "avatar_pratinjau")

    fieldsets = (
        (None, {"fields": ("surel", "nama_pengguna", "password")}),
        ("Data pribadi", {"fields": ("nama_lengkap", "avatar_pratinjau")}),
        (
            "Preferensi",
            {"fields": ("bahasa", "tema", "surel_terverifikasi", "setuju_syarat")},
        ),
        (
            "Hak akses",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        ("Jejak waktu", {"fields": ("tanggal_gabung", "terakhir_masuk")}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "surel",
                    "nama_pengguna",
                    "nama_lengkap",
                    "password1",
                    "password2",
                    "is_staff",
                ),
            },
        ),
    )

    @admin.display(description="avatar")
    def avatar_pratinjau(self, obj):
        """Menampilkan pratinjau avatar pengguna."""
        profil = getattr(obj, "profil", None)
        if profil and profil.avatar:
            return format_html(
                '<img src="{}" alt="avatar" style="height:56px;border-radius:8px" />',
                profil.avatar.url,
            )
        return "-"


@admin.register(SesiPengguna)
class AdminSesiPengguna(admin.ModelAdmin):
    """Panel pemantauan sesi aktif."""

    list_display = ("pengguna", "perangkat", "alamat_ip", "terakhir_aktif", "dicabut_pada")
    list_filter = ("dicabut_pada",)
    search_fields = ("pengguna__surel", "pengguna__nama_pengguna", "alamat_ip")
    readonly_fields = ("kunci_sesi", "dibuat_pada", "terakhir_aktif")


@admin.register(TokenAturUlangSandi)
class AdminTokenAturUlang(admin.ModelAdmin):
    """Panel pemantauan token atur ulang sandi."""

    list_display = ("pengguna", "dibuat_pada", "kedaluwarsa_pada", "digunakan_pada")
    list_filter = ("digunakan_pada",)
    search_fields = ("pengguna__surel",)
    readonly_fields = ("pengguna", "sidik_token", "dibuat_pada", "kedaluwarsa_pada", "digunakan_pada")


@admin.register(TokenVerifikasiSurel)
class AdminTokenVerifikasi(admin.ModelAdmin):
    """Panel pemantauan token verifikasi surel."""

    list_display = ("pengguna", "dibuat_pada", "kedaluwarsa_pada", "digunakan_pada")
    list_filter = ("digunakan_pada",)
    search_fields = ("pengguna__surel",)
    readonly_fields = ("pengguna", "sidik_token", "dibuat_pada", "kedaluwarsa_pada", "digunakan_pada")
