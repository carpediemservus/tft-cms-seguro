"""Conecta los eventos de autenticación con el registro de seguridad."""
from axes.signals import user_locked_out
from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver

from .logging import log_security_event
from .models import SecurityEvent


@receiver(user_logged_in)
def on_login(sender, request, user, **kwargs):
    log_security_event(SecurityEvent.LOGIN_OK, user.get_username(), request)


@receiver(user_login_failed)
def on_login_failed(sender, credentials, request=None, **kwargs):
    # Solo el nombre de usuario; la contraseña nunca se registra.
    log_security_event(SecurityEvent.LOGIN_FAILED, credentials.get("username", ""), request)


@receiver(user_locked_out)
def on_lockout(sender, request, username, ip_address, **kwargs):
    log_security_event(SecurityEvent.LOCKOUT, username, request, "bloqueo por intentos fallidos")
