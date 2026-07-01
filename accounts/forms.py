from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Profile


class RegistrationForm(UserCreationForm):
    full_name = forms.CharField(max_length=300)
    email = forms.EmailField(required=True)
    designation = forms.CharField(max_length=120, required=False)
    department = forms.CharField(max_length=120, required=False)
    contact_information = forms.CharField(max_length=255, required=False)

    class Meta:
        model = User
        fields = ["full_name", "email", "username", "password1", "password2"]

    def save(self, commit=True):
        user = super().save(commit=False)
        parts = self.cleaned_data["full_name"].split(" ", 1)
        user.first_name = parts[0]
        user.last_name = parts[1] if len(parts) > 1 else ""
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            profile = user.profile
            profile.designation = self.cleaned_data["designation"]
            profile.department = self.cleaned_data["department"]
            profile.contact_information = self.cleaned_data["contact_information"]
            profile.save()
        return user


class ProfileForm(forms.ModelForm):
    full_name = forms.CharField(max_length=300)
    email = forms.EmailField(required=True)
    designation = forms.CharField(max_length=120, required=False)
    department = forms.CharField(max_length=120, required=False)
    contact_information = forms.CharField(max_length=255, required=False)
    profile_photo = forms.ImageField(required=False)

    class Meta:
        model = User
        fields = ["username", "full_name", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        profile = getattr(self.instance, "profile", None)
        self.fields["full_name"].initial = self.instance.get_full_name()
        if profile:
            self.fields["designation"].initial = profile.designation
            self.fields["department"].initial = profile.department
            self.fields["contact_information"].initial = profile.contact_information

    def save(self, commit=True):
        user = super().save(commit=False)
        parts = self.cleaned_data["full_name"].split(" ", 1)
        user.first_name = parts[0]
        user.last_name = parts[1] if len(parts) > 1 else ""
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            profile = user.profile
            profile.designation = self.cleaned_data["designation"]
            profile.department = self.cleaned_data["department"]
            profile.contact_information = self.cleaned_data["contact_information"]
            if self.cleaned_data.get("profile_photo"):
                profile.profile_photo = self.cleaned_data["profile_photo"]
            profile.save()
        return user
