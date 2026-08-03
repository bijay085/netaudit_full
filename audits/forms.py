from pathlib import Path

from django import forms
from django.conf import settings
from django.contrib.auth import password_validation
from django.contrib.auth.forms import PasswordChangeForm, UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.forms.models import ModelForm

from .models import Audit
from .services import RouterOSExportValidator


def _blank_password_help(form, password1="password1", password2="password2"):
    if password1 in form.fields:
        form.fields[password1].help_text = ""
        form.fields[password1].widget.attrs.setdefault("autocomplete", "new-password")
    if password2 in form.fields:
        form.fields[password2].help_text = "Enter the same password as before, for verification."
        form.fields[password2].widget.attrs.setdefault("autocomplete", "new-password")


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _blank_password_help(self)

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account already uses this email address.")
        return email

    def _post_clean(self):
        ModelForm._post_clean(self)
        password = self.cleaned_data.get("password1")
        if password:
            try:
                password_validation.validate_password(password, self.instance)
            except ValidationError as error:
                self.add_error("password1", error)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"].lower()
        user.is_staff = False
        user.is_superuser = False
        user.is_active = True
        if commit:
            user.save()
        return user


class ProfileUpdateForm(forms.ModelForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(
            attrs={
                "placeholder": "name@example.com",
                "autocomplete": "email",
            }
        ),
    )

    class Meta:
        model = User
        fields = (
            "first_name",
            "last_name",
            "email",
        )
        widgets = {
            "first_name": forms.TextInput(
                attrs={
                    "placeholder": "First name",
                    "autocomplete": "given-name",
                }
            ),
            "last_name": forms.TextInput(
                attrs={
                    "placeholder": "Last name",
                    "autocomplete": "family-name",
                }
            ),
        }

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        duplicate = User.objects.filter(
            email__iexact=email,
        ).exclude(
            pk=self.instance.pk,
        )

        if duplicate.exists():
            raise forms.ValidationError(
                "Another account already uses this email address."
            )

        return email


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("username", "email", "first_name", "last_name")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        qs = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("An account already uses this email address.")
        return email


class ProfilePasswordForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _blank_password_help(self, "new_password1", "new_password2")

    def clean_new_password1(self):
        password1 = self.cleaned_data.get("new_password1")
        if password1:
            try:
                password_validation.validate_password(password1, self.user)
            except ValidationError as error:
                raise ValidationError(error.messages)
        return password1

    def clean_new_password2(self):
        password1 = self.cleaned_data.get("new_password1")
        password2 = self.cleaned_data.get("new_password2")
        if password1 and password2 and password1 != password2:
            raise ValidationError(
                self.error_messages["password_mismatch"],
                code="password_mismatch",
            )
        return password2


class AdminUserCreateForm(UserCreationForm):
    ACCESS_LEVEL_CHOICES = (
        ("user", "Normal user"),
        ("admin", "Administrator"),
    )

    ACCOUNT_STATUS_CHOICES = (
        ("active", "Active"),
        ("inactive", "Inactive"),
    )

    email = forms.EmailField(required=True)

    access_level = forms.ChoiceField(
        choices=ACCESS_LEVEL_CHOICES,
        initial="user",
        label="Access level",
    )

    account_status = forms.ChoiceField(
        choices=ACCOUNT_STATUS_CHOICES,
        initial="active",
        label="Account status",
    )

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "access_level",
            "account_status",
            "password1",
            "password2",
        )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "An account already uses this email address."
            )

        return email

    def save(self, commit=True):
        user = super().save(commit=False)

        access_level = self.cleaned_data["access_level"]
        account_status = self.cleaned_data["account_status"]

        user.email = self.cleaned_data["email"]
        user.is_active = account_status == "active"
        user.is_staff = access_level == "admin"
        user.is_superuser = access_level == "admin"

        if commit:
            user.save()

        return user


class AdminUserUpdateForm(forms.ModelForm):
    ACCESS_LEVEL_CHOICES = (
        ("user", "Normal user"),
        ("admin", "Administrator"),
    )

    ACCOUNT_STATUS_CHOICES = (
        ("active", "Active"),
        ("inactive", "Inactive"),
    )

    email = forms.EmailField(required=True)

    access_level = forms.ChoiceField(
        choices=ACCESS_LEVEL_CHOICES,
        label="Access level",
    )

    account_status = forms.ChoiceField(
        choices=ACCOUNT_STATUS_CHOICES,
        label="Account status",
    )

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "access_level",
            "account_status",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["access_level"].initial = (
            "admin"
            if self.instance.is_superuser
            else "user"
        )

        self.fields["account_status"].initial = (
            "active"
            if self.instance.is_active
            else "inactive"
        )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        duplicate = User.objects.filter(
            email__iexact=email,
        ).exclude(pk=self.instance.pk)

        if duplicate.exists():
            raise forms.ValidationError(
                "An account already uses this email address."
            )

        return email

    def save(self, commit=True):
        user = super().save(commit=False)

        access_level = self.cleaned_data["access_level"]
        account_status = self.cleaned_data["account_status"]

        user.email = self.cleaned_data["email"]
        user.is_active = account_status == "active"
        user.is_staff = access_level == "admin"
        user.is_superuser = access_level == "admin"

        if commit:
            user.save()

        return user


class AuditUploadForm(forms.ModelForm):
    class Meta:
        model = Audit
        fields = ("title", "config_file")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g. Lab router check"}),
            "config_file": forms.ClearableFileInput(
                attrs={
                    "accept": ".rsc,.txt",
                    "class": "file-input",
                }
            ),
        }

    def clean_config_file(self):
        uploaded = self.cleaned_data["config_file"]
        suffix = Path(uploaded.name).suffix.lower()
        if suffix not in {".rsc", ".txt"}:
            raise forms.ValidationError("Upload a MikroTik .rsc or plain-text .txt export.")
        if uploaded.size > settings.NETAUDIT_MAX_UPLOAD_SIZE_BYTES:
            raise forms.ValidationError(
                f"The configuration file must not exceed {settings.NETAUDIT_MAX_UPLOAD_SIZE_MB} MB."
            )
        sample = uploaded.read()
        uploaded.seek(0)
        if b"\x00" in sample[:4096]:
            raise forms.ValidationError("The uploaded file appears to be binary, not a text export.")
        for encoding in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                text = sample.decode(encoding)
                break
            except UnicodeDecodeError:
                text = ""
        if not text:
            raise forms.ValidationError("The uploaded file encoding is not supported.")
        try:
            RouterOSExportValidator().validate(text)
        except ValueError as error:
            raise forms.ValidationError(str(error)) from error
        return uploaded
