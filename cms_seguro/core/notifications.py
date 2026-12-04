"""Avisos al usuario cuando cambian sus credenciales o permisos (ASVS V2.2.3, V2.5.5)."""
from django.core.mail import send_mail


def notify_user(user, subject, message):
    if user.email:
        send_mail(subject, message, None, [user.email], fail_silently=True)
