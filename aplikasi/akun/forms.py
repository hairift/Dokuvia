"""
Formulir autentikasi dan pengaturan akun.
"""

from __future__ import annotations

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

Pengguna = get_user_model()

KELAS_ISIAN = (
    "w-full rounded-lg border border-[var(--garis-kuat)] bg-[var(--permukaan)] "
    "px-3.5 py-2.5 text-sm text-[var(--teks)] placeholder:text-[var(--teks-redup)] "
    "transition-colors duration-150 "
    "focus:border-[var(--aksen)] focus:outline-none focus:ring-2 focus:ring-[var(--aksen-cincin)]"
)

KELAS_CENTANG = (
    "h-4 w-4 rounded border-[var(--garis-kuat)] text-[var(--aksen)] "
    "focus:ring-2 focus:ring-[var(--aksen-cincin)]"
)


class FormulirMasuk(AuthenticationForm):
    """
    Formulir masuk dengan satu kolom identitas.

    Kolom identitas menerima alamat surel maupun nama pengguna.
    """

    identitas = forms.CharField(
        label="Surel atau nama pengguna",
        widget=forms.TextInput(
            attrs={
                "class": KELAS_ISIAN,
                "placeholder": "nama@contoh.com",
                "autocomplete": "username",
                "autofocus": True,
                "id": "id_identitas",
            }
        ),
    )
    sandi = forms.CharField(
        label="Sandi",
        widget=forms.PasswordInput(
            attrs={
                "class": KELAS_ISIAN,
                "placeholder": "Masukkan sandi",
                "autocomplete": "current-password",
                "id": "id_sandi",
            }
        ),
    )
    ingat_saya = forms.BooleanField(
        label="Ingat saya di perangkat ini",
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={"class": KELAS_CENTANG, "id": "id_ingat_saya"}),
    )

    error_messages = {
        "invalid_login": (
            "Surel atau sandi yang Anda masukkan tidak cocok. "
            "Periksa kembali lalu coba lagi."
        ),
        "inactive": "Akun ini sedang dinonaktifkan. Hubungi administrator.",
    }

    def __init__(self, request=None, *args, **kwargs):
        super().__init__(request, *args, **kwargs)
        # Kolom bawaan diganti oleh kolom identitas.
        self.fields.pop("username", None)
        self.fields.pop("password", None)

    def clean(self):
        """Memvalidasi identitas dan sandi melalui backend autentikasi."""
        identitas = self.cleaned_data.get("identitas")
        sandi = self.cleaned_data.get("sandi")

        if identitas and sandi:
            from django.contrib.auth import authenticate

            self.user_cache = authenticate(
                self.request, username=identitas, password=sandi
            )

            if self.user_cache is None:
                raise ValidationError(self.error_messages["invalid_login"], code="invalid_login")

            self.confirm_login_allowed(self.user_cache)

        return self.cleaned_data


class FormulirDaftar(forms.ModelForm):
    """Formulir pendaftaran akun baru."""

    sandi1 = forms.CharField(
        label="Sandi",
        min_length=10,
        help_text="Minimal 10 karakter, mengandung huruf dan angka.",
        widget=forms.PasswordInput(
            attrs={
                "class": KELAS_ISIAN,
                "placeholder": "Buat sandi yang kuat",
                "autocomplete": "new-password",
                "id": "id_sandi1",
            }
        ),
    )
    sandi2 = forms.CharField(
        label="Ulangi sandi",
        widget=forms.PasswordInput(
            attrs={
                "class": KELAS_ISIAN,
                "placeholder": "Ketik ulang sandi",
                "autocomplete": "new-password",
                "id": "id_sandi2",
            }
        ),
    )
    setuju_syarat = forms.BooleanField(
        label="Saya menyetujui syarat layanan dan kebijakan privasi",
        error_messages={
            "required": "Anda perlu menyetujui syarat layanan untuk melanjutkan."
        },
        widget=forms.CheckboxInput(attrs={"class": KELAS_CENTANG, "id": "id_setuju_syarat"}),
    )

    class Meta:
        model = Pengguna
        fields = ["nama_lengkap", "surel", "nama_pengguna"]
        widgets = {
            "nama_lengkap": forms.TextInput(
                attrs={
                    "class": KELAS_ISIAN,
                    "placeholder": "Nama lengkap Anda",
                    "autocomplete": "name",
                    "id": "id_nama_lengkap",
                }
            ),
            "surel": forms.EmailInput(
                attrs={
                    "class": KELAS_ISIAN,
                    "placeholder": "nama@contoh.com",
                    "autocomplete": "email",
                    "id": "id_surel",
                }
            ),
            "nama_pengguna": forms.TextInput(
                attrs={
                    "class": KELAS_ISIAN,
                    "placeholder": "huruf, angka, titik, garis bawah",
                    "autocomplete": "username",
                    "id": "id_nama_pengguna",
                }
            ),
        }
        labels = {
            "nama_lengkap": "Nama lengkap",
            "surel": "Alamat surel",
            "nama_pengguna": "Nama pengguna",
        }

    def clean_surel(self):
        """Menyeragamkan huruf dan memeriksa keunikan surel."""
        surel = self.cleaned_data["surel"].strip().lower()

        if Pengguna.objects.filter(surel__iexact=surel).exists():
            raise ValidationError("Alamat surel ini sudah terdaftar. Coba masuk atau atur ulang sandi.")

        return surel

    def clean_nama_pengguna(self):
        """Memeriksa keunikan nama pengguna."""
        nama = self.cleaned_data["nama_pengguna"].strip().lower()

        if Pengguna.objects.filter(nama_pengguna__iexact=nama).exists():
            raise ValidationError("Nama pengguna ini sudah dipakai. Pilih nama lain.")

        return nama

    def clean(self):
        """Memastikan kedua isian sandi sama."""
        data = super().clean()
        sandi1 = data.get("sandi1")
        sandi2 = data.get("sandi2")

        if sandi1 and sandi2 and sandi1 != sandi2:
            self.add_error("sandi2", "Konfirmasi sandi tidak sama dengan sandi yang dimasukkan.")

        return data

    def _post_clean(self):
        """Menjalankan validator sandi Django setelah kolom lain bersih."""
        super()._post_clean()

        sandi = self.cleaned_data.get("sandi1")
        if not sandi:
            return

        from django.contrib.auth.password_validation import validate_password

        pengguna_sementara = Pengguna(
            surel=self.cleaned_data.get("surel", ""),
            nama_pengguna=self.cleaned_data.get("nama_pengguna", ""),
            nama_lengkap=self.cleaned_data.get("nama_lengkap", ""),
        )

        try:
            validate_password(sandi, pengguna_sementara)
        except ValidationError as galat:
            self.add_error("sandi1", galat)

    def simpan(self) -> Pengguna:
        """Menyimpan pengguna baru beserta profil awalnya."""
        pengguna = Pengguna.objects.create_user(
            surel=self.cleaned_data["surel"],
            nama_pengguna=self.cleaned_data["nama_pengguna"],
            sandi=self.cleaned_data["sandi1"],
            nama_lengkap=self.cleaned_data["nama_lengkap"],
            setuju_syarat=True,
        )
        pengguna.ambil_profil()
        return pengguna


class FormulirLupaSandi(forms.Form):
    """Formulir permintaan tautan atur ulang sandi."""

    surel = forms.EmailField(
        label="Alamat surel",
        widget=forms.EmailInput(
            attrs={
                "class": KELAS_ISIAN,
                "placeholder": "nama@contoh.com",
                "autocomplete": "email",
                "autofocus": True,
                "id": "id_surel",
            }
        ),
    )


class FormulirAturUlangSandi(forms.Form):
    """Formulir penetapan sandi baru."""

    sandi1 = forms.CharField(
        label="Sandi baru",
        min_length=10,
        widget=forms.PasswordInput(
            attrs={
                "class": KELAS_ISIAN,
                "placeholder": "Sandi baru",
                "autocomplete": "new-password",
                "autofocus": True,
                "id": "id_sandi1",
            }
        ),
    )
    sandi2 = forms.CharField(
        label="Ulangi sandi baru",
        widget=forms.PasswordInput(
            attrs={
                "class": KELAS_ISIAN,
                "placeholder": "Ketik ulang sandi baru",
                "autocomplete": "new-password",
                "id": "id_sandi2",
            }
        ),
    )

    def __init__(self, *args, pengguna=None, **kwargs):
        self.pengguna = pengguna
        super().__init__(*args, **kwargs)

    def clean(self):
        """Memastikan kedua sandi sama dan memenuhi aturan kekuatan."""
        data = super().clean()
        sandi1 = data.get("sandi1")
        sandi2 = data.get("sandi2")

        if sandi1 and sandi2 and sandi1 != sandi2:
            self.add_error("sandi2", "Konfirmasi sandi tidak sama.")

        if sandi1 and self.pengguna is not None:
            from django.contrib.auth.password_validation import validate_password

            try:
                validate_password(sandi1, self.pengguna)
            except ValidationError as galat:
                self.add_error("sandi1", galat)

        return data


class FormulirProfil(forms.Form):
    """Formulir penyuntingan profil pengguna."""

    nama_lengkap = forms.CharField(
        label="Nama lengkap",
        max_length=150,
        widget=forms.TextInput(attrs={"class": KELAS_ISIAN, "id": "id_nama_lengkap"}),
    )
    nama_tampilan = forms.CharField(
        label="Nama tampilan",
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={"class": KELAS_ISIAN, "id": "id_nama_tampilan"}),
    )
    institusi = forms.CharField(
        label="Institusi atau perusahaan",
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={"class": KELAS_ISIAN, "id": "id_institusi"}),
    )
    jabatan = forms.CharField(
        label="Jabatan",
        max_length=120,
        required=False,
        widget=forms.TextInput(attrs={"class": KELAS_ISIAN, "id": "id_jabatan"}),
    )
    nomor_telepon = forms.CharField(
        label="Nomor telepon",
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={"class": KELAS_ISIAN, "id": "id_nomor_telepon"}),
    )
    situs_web = forms.URLField(
        label="Situs web",
        max_length=255,
        required=False,
        widget=forms.URLInput(attrs={"class": KELAS_ISIAN, "id": "id_situs_web"}),
    )
    avatar = forms.ImageField(
        label="Avatar",
        required=False,
        widget=forms.ClearableFileInput(
            attrs={"class": KELAS_ISIAN, "accept": "image/png,image/jpeg,image/webp", "id": "id_avatar"}
        ),
    )
    zona_waktu = forms.ChoiceField(
        label="Zona waktu",
        required=False,
        choices=[
            ("Asia/Jakarta", "Waktu Indonesia Barat (WIB)"),
            ("Asia/Makassar", "Waktu Indonesia Tengah (WITA)"),
            ("Asia/Jayapura", "Waktu Indonesia Timur (WIT)"),
            ("Asia/Singapore", "Singapura"),
            ("UTC", "UTC"),
        ],
        widget=forms.Select(attrs={"class": KELAS_ISIAN, "id": "id_zona_waktu"}),
    )

    def clean_avatar(self):
        """Membatasi ukuran berkas avatar."""
        avatar = self.cleaned_data.get("avatar")

        if avatar and hasattr(avatar, "size") and avatar.size > 2 * 1024 * 1024:
            raise ValidationError("Ukuran avatar maksimal 2 MB.")

        return avatar


class FormulirUbahSandi(forms.Form):
    """Formulir perubahan sandi bagi pengguna yang sudah masuk."""

    sandi_lama = forms.CharField(
        label="Sandi saat ini",
        widget=forms.PasswordInput(
            attrs={
                "class": KELAS_ISIAN,
                "autocomplete": "current-password",
                "id": "id_sandi_lama",
            }
        ),
    )
    sandi_baru = forms.CharField(
        label="Sandi baru",
        min_length=10,
        widget=forms.PasswordInput(
            attrs={
                "class": KELAS_ISIAN,
                "autocomplete": "new-password",
                "id": "id_sandi_baru",
            }
        ),
    )
    sandi_ulang = forms.CharField(
        label="Ulangi sandi baru",
        widget=forms.PasswordInput(
            attrs={
                "class": KELAS_ISIAN,
                "autocomplete": "new-password",
                "id": "id_sandi_ulang",
            }
        ),
    )

    def __init__(self, *args, pengguna=None, **kwargs):
        self.pengguna = pengguna
        super().__init__(*args, **kwargs)

    def clean_sandi_lama(self):
        """Memverifikasi sandi lama."""
        sandi = self.cleaned_data.get("sandi_lama")

        if self.pengguna and not self.pengguna.check_password(sandi):
            raise ValidationError("Sandi saat ini tidak cocok.")

        return sandi

    def clean(self):
        """Memastikan sandi baru konsisten dan memenuhi aturan."""
        data = super().clean()
        sandi_baru = data.get("sandi_baru")
        sandi_ulang = data.get("sandi_ulang")

        if sandi_baru and sandi_ulang and sandi_baru != sandi_ulang:
            self.add_error("sandi_ulang", "Konfirmasi sandi tidak sama.")

        if sandi_baru and self.pengguna is not None:
            from django.contrib.auth.password_validation import validate_password

            try:
                validate_password(sandi_baru, self.pengguna)
            except ValidationError as galat:
                self.add_error("sandi_baru", galat)

        return data


class FormulirHapusAkun(forms.Form):
    """Formulir konfirmasi penghapusan akun."""

    sandi = forms.CharField(
        label="Sandi saat ini",
        widget=forms.PasswordInput(
            attrs={"class": KELAS_ISIAN, "id": "id_sandi", "autocomplete": "current-password"}
        ),
    )
    konfirmasi = forms.CharField(
        label="Ketik HAPUS untuk melanjutkan",
        widget=forms.TextInput(
            attrs={"class": KELAS_ISIAN, "id": "id_konfirmasi", "placeholder": "HAPUS"}
        ),
    )

    def __init__(self, *args, pengguna=None, **kwargs):
        self.pengguna = pengguna
        super().__init__(*args, **kwargs)

    def clean(self):
        """Memastikan sandi benar dan kata konfirmasi tepat."""
        data = super().clean()

        if self.pengguna and not self.pengguna.check_password(data.get("sandi", "")):
            self.add_error("sandi", "Sandi tidak cocok.")

        if (data.get("konfirmasi") or "").strip().upper() != "HAPUS":
            self.add_error("konfirmasi", "Ketik HAPUS dengan huruf kapital untuk mengonfirmasi.")

        return data
