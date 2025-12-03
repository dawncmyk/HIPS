# Client\forms.py
from django import forms
from django.contrib.auth.models import User

class ClientRegisterForm(forms.ModelForm):
    first_name = forms.CharField(
        widget=forms.TextInput(attrs={"placeholder": "Enter your first name"}),
        label="First Name",
        max_length=30,
        required=True
    )
    last_name = forms.CharField(
        widget=forms.TextInput(attrs={"placeholder": "Enter your last name"}),
        label="Last Name",
        max_length=30,
        required=True
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"placeholder": "At least 8 characters"}),
        label="Password",
        min_length=8
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"placeholder": "Re-enter your password"}),
        label="Confirm Password"
    )

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "password"]
        widgets = {
            "email": forms.EmailInput(attrs={"placeholder": "example@example.com"}),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("This email is already registered.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords do not match")

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.set_password(self.cleaned_data["password"])
        user.is_active = False  # require email verification
        if commit:
            user.save()
        return user