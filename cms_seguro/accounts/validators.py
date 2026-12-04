from django.core.exceptions import ValidationError


class MaximumLengthValidator:
    """Rechaza contraseñas de más de `max_length` caracteres (ASVS V2.1.2)."""

    def __init__(self, max_length=128):
        self.max_length = max_length

    def validate(self, password, user=None):
        if len(password) > self.max_length:
            raise ValidationError(f"La contraseña no puede superar {self.max_length} caracteres.", code="password_too_long")

    def get_help_text(self):
        return f"Tu contraseña no puede superar {self.max_length} caracteres."
