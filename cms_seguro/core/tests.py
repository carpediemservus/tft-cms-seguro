from django.conf import settings
from django.test import SimpleTestCase, TestCase

from .logging import log_security_event
from .models import SecurityEvent
from .security import sanitize_html


class SanitizerTests(SimpleTestCase):
    def test_removes_scripts_and_handlers(self):
        out = sanitize_html('<p onclick="x()">a</p><script>b</script><iframe src="//evil"></iframe>')
        self.assertEqual(out, "<p>a</p>")

    def test_keeps_safe_links_and_adds_rel(self):
        out = sanitize_html('<a href="https://example.com">e</a><a href="javascript:alert(1)">j</a>')
        self.assertIn('href="https://example.com"', out)
        self.assertIn("noopener", out)
        self.assertNotIn("javascript", out)


class SecureConfigurationTests(SimpleTestCase):
    """RNF7: comprobaciones sobre la configuración cargada."""

    def test_debug_disabled_by_default(self):
        self.assertFalse(settings.DEBUG)

    def test_transport_and_cookie_settings(self):
        self.assertTrue(settings.SECURE_SSL_REDIRECT)
        self.assertGreaterEqual(settings.SECURE_HSTS_SECONDS, 31536000)
        self.assertTrue(settings.SESSION_COOKIE_SECURE and settings.CSRF_COOKIE_SECURE)
        self.assertEqual(settings.X_FRAME_OPTIONS, "DENY")

    def test_argon2_is_first_hasher(self):
        self.assertIn("Argon2", settings.PASSWORD_HASHERS[0])


class SecurityHeadersTests(TestCase):
    def test_headers_on_https_response(self):
        r = self.client.get("/", secure=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("max-age=31536000", r["Strict-Transport-Security"])
        self.assertEqual(r["X-Content-Type-Options"], "nosniff")
        self.assertEqual(r["X-Frame-Options"], "DENY")
        self.assertIn("frame-ancestors 'none'", r["Content-Security-Policy"])
        self.assertEqual(r["Referrer-Policy"], "same-origin")

    def test_http_is_redirected_to_https(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 301)
        self.assertTrue(r["Location"].startswith("https://"))


class SecurityLogTests(TestCase):
    def test_event_is_persisted(self):
        log_security_event(SecurityEvent.ACCESS_DENIED, "autor2", None, "editar artículo 1")
        ev = SecurityEvent.objects.get()
        self.assertEqual((ev.event_type, ev.username), ("access_denied", "autor2"))
