from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

User = get_user_model()

MIN_PASSWORD_LENGTH = 12  # keep in step with AUTH_PASSWORD_VALIDATORS
GENERIC_LOGIN_ERROR = "Email or password is incorrect. Check them and try again."


class SignupForm(forms.Form):
    email = forms.EmailField(max_length=254)
    password = forms.CharField(strip=False, widget=forms.PasswordInput)

    error_messages = {
        "email_invalid": "Enter a valid email, like asha@example.com.",
        "email_required": "Enter your email.",
        "email_taken": "An account with this email already exists. Sign in instead.",
        "password_required": "Enter a password.",
    }

    def clean_email(self):
        email = User.objects.normalize_email(self.cleaned_data["email"])
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError(self.error_messages["email_taken"], code="taken")
        return email

    def clean_password(self):
        password = self.cleaned_data["password"]
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ValidationError(
                f"Password needs at least {MIN_PASSWORD_LENGTH} characters. "
                f"You have {len(password)}.",
                code="too_short",
            )
        email = self.data.get("email", "")
        validate_password(password, user=User(email=email))
        return password

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].error_messages.update(
            invalid=self.error_messages["email_invalid"],
            required=self.error_messages["email_required"],
        )
        self.fields["password"].error_messages["required"] = self.error_messages[
            "password_required"
        ]

    def save(self):
        return User.objects.create_user(self.cleaned_data["email"], self.cleaned_data["password"])


class LoginForm(AuthenticationForm):
    """One generic error for wrong email, wrong password, inactive or unknown account."""

    error_messages = {"invalid_login": GENERIC_LOGIN_ERROR, "inactive": GENERIC_LOGIN_ERROR}

    def clean_username(self):
        return User.objects.normalize_email(self.cleaned_data["username"])

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].error_messages["required"] = "Enter your email."
        self.fields["password"].error_messages["required"] = "Enter your password."


class ResetRequestForm(forms.Form):
    email = forms.EmailField(max_length=254)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].error_messages.update(
            invalid="Enter a valid email, like asha@example.com.",
            required="Enter your email.",
        )


class ResetConfirmForm(forms.Form):
    """New password, held to the same rules as sign-up."""

    password = forms.CharField(strip=False, widget=forms.PasswordInput)

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["password"].error_messages["required"] = "Enter a new password."

    def clean_password(self):
        password = self.cleaned_data["password"]
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ValidationError(
                f"Password needs at least {MIN_PASSWORD_LENGTH} characters. "
                f"You have {len(password)}.",
                code="too_short",
            )
        validate_password(password, user=self.user)
        return password
