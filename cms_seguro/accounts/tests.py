from axes.utils import reset
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from core.models import SecurityEvent

PASSWORD = "Clave-de-prueba-2026"


@override_settings(SECURE_SSL_REDIRECT=False)
class AuthenticationTests(TestCase):
    """RNF1, RNF2 y RNF9."""

    def setUp(self):
        reset()
        self.user = get_user_model().objects.create_user("autor1", "a@example.com", PASSWORD)
        self.user.groups.add(Group.objects.get(name="Autor"))

    def login(self, client, password):
        return client.post(reverse("login"), {"username": "autor1", "password": password}, REMOTE_ADDR="10.0.0.5")

    def test_password_stored_with_argon2(self):
        self.assertTrue(self.user.password.startswith("argon2"))

    def test_registration_assigns_author_role_and_rejects_weak_password(self):
        c = Client()
        weak = c.post(reverse("register"), {"username": "nuevo", "email": "n@example.com",
                                            "password1": "12345678", "password2": "12345678", "accept_privacy": "on"})
        self.assertEqual(weak.status_code, 200)
        self.assertFalse(get_user_model().objects.filter(username="nuevo").exists())
        ok = c.post(reverse("register"), {"username": "nuevo", "email": "n@example.com",
                                          "password1": "Una-clave-larga-2077", "password2": "Una-clave-larga-2077",
                                          "accept_privacy": "on"})
        self.assertEqual(ok.status_code, 302)
        self.assertTrue(get_user_model().objects.get(username="nuevo").groups.filter(name="Autor").exists())

    def test_lockout_after_five_failures(self):
        c = Client()
        for _ in range(5):
            self.login(c, "incorrecta")
        r = self.login(c, PASSWORD)  # contraseña correcta, pero la cuenta ya está bloqueada
        self.assertEqual(r.status_code, 429)
        self.assertNotIn("_auth_user_id", c.session)
        self.assertTrue(SecurityEvent.objects.filter(event_type="lockout", username="autor1").exists())

    def test_failed_login_is_logged_without_password(self):
        self.login(Client(), "secreto-equivocado")
        ev = SecurityEvent.objects.filter(event_type="login_failed").first()
        self.assertEqual(ev.username, "autor1")
        self.assertNotIn("secreto-equivocado", ev.detail)

    def test_session_id_rotates_on_login(self):
        c = Client()
        c.get(reverse("login"))
        c.session.save()
        before = c.session.session_key
        r = self.login(c, PASSWORD)
        self.assertEqual(r.status_code, 302)
        self.assertNotEqual(before, c.session.session_key)
        self.assertTrue(SecurityEvent.objects.filter(event_type="login_ok").exists())

    def test_session_cookie_flags(self):
        r = self.login(Client(), PASSWORD)
        cookie = r.cookies["__Host-sessionid"]
        self.assertTrue(cookie["httponly"])
        self.assertTrue(cookie["secure"])
        self.assertEqual(cookie["samesite"], "Strict")

    def test_password_length_limits(self):
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            validate_password("Corta-1234")  # 10 caracteres
        with self.assertRaises(ValidationError):
            validate_password("x" * 129)
        validate_password("frase de paso larga con espacios y emojis 🙂" + "a" * 20)

    def test_password_change_requires_current_password(self):
        c = Client()
        c.force_login(self.user)
        r = c.post(reverse("password_change"), {"old_password": "mala", "new_password1": "Otra-clave-segura-99",
                                                "new_password2": "Otra-clave-segura-99"})
        self.assertEqual(r.status_code, 200)
        r = c.post(reverse("password_change"), {"old_password": PASSWORD, "new_password1": "Otra-clave-segura-99",
                                                "new_password2": "Otra-clave-segura-99"})
        self.assertEqual(r.status_code, 302)
        from django.core import mail
        self.assertEqual(len(mail.outbox), 1)  # aviso al usuario
        self.assertTrue(SecurityEvent.objects.filter(event_type="password_changed").exists())

    def test_registration_requires_privacy_consent(self):
        r = Client().post(reverse("register"), {"username": "sinconsentimiento", "email": "s@example.com",
                                                "password1": "Una-clave-larga-2077", "password2": "Una-clave-larga-2077"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(get_user_model().objects.filter(username="sinconsentimiento").exists())

    def test_authenticated_pages_are_not_cached(self):
        c = Client()
        c.force_login(self.user)
        r = c.get(reverse("articles:dashboard"))
        self.assertIn("no-store", r["Cache-Control"])
