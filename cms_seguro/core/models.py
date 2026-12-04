from django.db import models


class SecurityEvent(models.Model):
    """Evento de seguridad persistido (RNF9). No guarda contraseñas ni tokens."""

    LOGIN_OK = "login_ok"
    LOGIN_FAILED = "login_failed"
    LOCKOUT = "lockout"
    ACCESS_DENIED = "access_denied"
    ROLE_CHANGED = "role_changed"
    ARTICLE_PUBLISHED = "article_published"
    UPLOAD_REJECTED = "upload_rejected"
    METHOD_REJECTED = "method_rejected"
    PASSWORD_CHANGED = "password_changed"
    RATE_LIMITED = "rate_limited"
    TYPES = [
        (LOGIN_OK, "Inicio de sesión correcto"),
        (LOGIN_FAILED, "Inicio de sesión fallido"),
        (LOCKOUT, "Bloqueo por intentos fallidos"),
        (ACCESS_DENIED, "Acceso denegado"),
        (ROLE_CHANGED, "Cambio de rol"),
        (ARTICLE_PUBLISHED, "Artículo publicado"),
        (UPLOAD_REJECTED, "Subida rechazada"),
        (METHOD_REJECTED, "Método HTTP rechazado"),
        (PASSWORD_CHANGED, "Contraseña cambiada"),
        (RATE_LIMITED, "Límite de operaciones superado"),
    ]

    event_type = models.CharField(max_length=32, choices=TYPES)
    username = models.CharField(max_length=150, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    detail = models.CharField(max_length=255, blank=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return f"{self.created:%Y-%m-%d %H:%M:%S} {self.event_type} {self.username}"
