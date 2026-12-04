from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    accept_privacy = forms.BooleanField(required=True, label="He leído y acepto el aviso de privacidad")

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "email")
