from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User


class BootstrapMixin:
    """Applies Bootstrap 5 classes without touching templates."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = "form-check-input" if isinstance(field.widget, forms.CheckboxInput) else "form-control"
            field.widget.attrs.setdefault("class", css)
            field.widget.attrs.setdefault("placeholder", field.label or "")


class SignUpForm(BootstrapMixin, UserCreationForm):
    class Meta:
        model = User
        fields = ("email", "first_name", "last_name", "job_title")


class LoginForm(BootstrapMixin, AuthenticationForm):
    username = forms.EmailField(label="Email")


class ProfileForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "job_title", "mfa_enabled")
