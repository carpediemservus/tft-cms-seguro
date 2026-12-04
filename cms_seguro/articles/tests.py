import io
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import Http404
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image as PILImage

from core.models import SecurityEvent

from .models import Article, Category, Image
from .services import ArticleService, CategoryService, UserRoleService

TMP_UPLOADS = tempfile.mkdtemp()


def png_bytes():
    buf = io.BytesIO()
    PILImage.new("RGB", (8, 8), "blue").save(buf, "PNG")
    return buf.getvalue()


@override_settings(SECURE_SSL_REDIRECT=False, UPLOAD_ROOT=__import__("pathlib").Path(TMP_UPLOADS))
class BaseCMSTest(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_UPLOADS, ignore_errors=True)

    def setUp(self):
        User = get_user_model()
        self.users = {}
        for name, role in [("autor1", "Autor"), ("autor2", "Autor"), ("editor1", "Editor"), ("admin1", "Administrador")]:
            u = User.objects.create_user(name, f"{name}@example.com", "Clave-de-prueba-2026")
            u.groups.add(Group.objects.get(name=role))
            self.users[name] = u
        self.cat = Category.objects.create(name="Noticias", slug="noticias")
        self.draft = Article.objects.create(title="Borrador de autor1", body="<p>privado</p>",
                                            author=self.users["autor1"], category=self.cat)

    def client_for(self, name, **kw):
        c = Client(**kw)
        c.force_login(self.users[name])
        return c


class AuthorizationServiceTests(BaseCMSTest):
    """RNF3 / Abuso 2: denegación por defecto y propiedad del recurso."""

    def test_author_can_edit_own_draft(self):
        a = ArticleService.update(self.users["autor1"], None, self.draft.pk, "Nuevo título", "<p>x</p>", self.cat)
        self.assertEqual(a.title, "Nuevo título")

    def test_author_cannot_edit_other_author_draft(self):
        with self.assertRaises(PermissionDenied):
            ArticleService.get_editable(self.users["autor2"], None, self.draft.pk)
        self.assertTrue(SecurityEvent.objects.filter(event_type="access_denied", username="autor2").exists())

    def test_author_cannot_edit_own_published_article(self):
        self.draft.status = Article.PUBLISHED
        self.draft.save()
        with self.assertRaises(PermissionDenied):
            ArticleService.get_editable(self.users["autor1"], None, self.draft.pk)

    def test_editor_can_edit_any_article(self):
        self.assertEqual(ArticleService.get_editable(self.users["editor1"], None, self.draft.pk), self.draft)

    def test_author_cannot_publish(self):
        with self.assertRaises(PermissionDenied):
            ArticleService.publish(self.users["autor1"], None, self.draft.pk)

    def test_editor_publishes_and_event_is_logged(self):
        ArticleService.publish(self.users["editor1"], None, self.draft.pk)
        self.draft.refresh_from_db()
        self.assertTrue(self.draft.is_published)
        self.assertTrue(SecurityEvent.objects.filter(event_type="article_published").exists())

    def test_draft_hidden_from_other_users(self):
        with self.assertRaises(Http404):
            ArticleService.get_visible(self.users["autor2"], self.draft.pk)

    def test_author_cannot_delete_other_draft(self):
        with self.assertRaises(PermissionDenied):
            ArticleService.delete(self.users["autor2"], None, self.draft.pk)
        self.assertTrue(Article.objects.filter(pk=self.draft.pk).exists())

    def test_author_cannot_create_category(self):
        with self.assertRaises(PermissionDenied):
            CategoryService.create(self.users["autor1"], None, "X", "x")

    def test_category_in_use_is_not_deleted(self):
        self.assertFalse(CategoryService.delete(self.users["editor1"], None, self.cat.pk))

    def test_only_admin_changes_roles(self):
        with self.assertRaises(PermissionDenied):
            UserRoleService.assign_role(self.users["editor1"], None, self.users["autor1"].pk, "Editor", "Clave-de-prueba-2026")
        with self.assertRaises(PermissionDenied):  # sin confirmar la contraseña
            UserRoleService.assign_role(self.users["admin1"], None, self.users["autor1"].pk, "Editor", "incorrecta")
        UserRoleService.assign_role(self.users["admin1"], None, self.users["autor1"].pk, "Editor", "Clave-de-prueba-2026")
        self.assertTrue(self.users["autor1"].groups.filter(name="Editor").exists())
        self.assertTrue(SecurityEvent.objects.filter(event_type="role_changed").exists())

    def test_admin_cannot_change_own_role(self):
        with self.assertRaises(PermissionDenied):
            UserRoleService.assign_role(self.users["admin1"], None, self.users["admin1"].pk, "Autor", "Clave-de-prueba-2026")


class IdorHttpTests(BaseCMSTest):
    def test_idor_edit_returns_403_and_does_not_modify(self):
        c = self.client_for("autor2")
        url = reverse("articles:edit", args=[self.draft.pk])
        self.assertEqual(c.get(url).status_code, 403)
        r = c.post(url, {"title": "hackeado", "category": self.cat.pk, "body": "x"})
        self.assertEqual(r.status_code, 403)
        self.draft.refresh_from_db()
        self.assertNotEqual(self.draft.title, "hackeado")

    def test_anonymous_cannot_read_draft(self):
        self.assertEqual(Client().get(reverse("articles:detail", args=[self.draft.pk])).status_code, 404)


class XssTests(BaseCMSTest):
    """RNF5 / Abuso 1."""

    PAYLOAD = '<p>hola</p><script>alert(1)</script><img src=x onerror=alert(2)><a href="javascript:alert(3)">x</a>'

    def test_payload_is_filtered_before_storage(self):
        a = ArticleService.create(self.users["autor1"], None, "XSS", self.PAYLOAD, self.cat)
        self.assertNotIn("<script", a.body)
        self.assertNotIn("onerror", a.body)
        self.assertNotIn("javascript:", a.body)
        self.assertIn("<p>hola</p>", a.body)

    def test_title_is_escaped_in_template(self):
        a = ArticleService.create(self.users["autor1"], None, "<script>alert(9)</script>", "<p>x</p>", self.cat)
        html = self.client_for("editor1").get(reverse("articles:detail", args=[a.pk])).content.decode()
        self.assertNotIn("<script>alert(9)</script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_csp_header_is_sent(self):
        r = Client().get(reverse("articles:list"))
        self.assertIn("script-src 'self'", r["Content-Security-Policy"])


class SqlInjectionTests(BaseCMSTest):
    """RNF4: la búsqueda usa el ORM y no expone borradores."""

    def test_search_with_sql_payload(self):
        r = Client().get(reverse("articles:list"), {"q": "' OR 1=1 --"})
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "Borrador de autor1")

    def test_union_payload_does_not_leak_hashes(self):
        r = Client().get(reverse("articles:list"), {"q": "' UNION SELECT password FROM auth_user --"})
        self.assertNotContains(r, "argon2")


class UploadTests(BaseCMSTest):
    """RNF6 / Abuso 3."""

    def upload(self, name, content, content_type):
        c = self.client_for("autor1")
        f = SimpleUploadedFile(name, content, content_type=content_type)
        return c.post(reverse("articles:upload", args=[self.draft.pk]), {"image": f})

    def test_valid_png_is_accepted_and_renamed(self):
        r = self.upload("foto.png", png_bytes(), "image/png")
        self.assertEqual(r.status_code, 302)
        img = Image.objects.get()
        self.assertNotIn("foto", img.stored_name)
        self.assertEqual(img.mime_type, "image/png")
        served = self.client_for("autor1").get(reverse("articles:image", args=[img.pk]))
        self.assertEqual(served["Content-Type"], "image/png")
        self.assertEqual(served["X-Content-Type-Options"], "nosniff")

    def test_double_extension_is_rejected(self):
        r = self.upload("imagen.jpg.html", b"<script>alert(1)</script>", "image/jpeg")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(Image.objects.count(), 0)
        self.assertTrue(SecurityEvent.objects.filter(event_type="upload_rejected").exists())

    def test_spoofed_mime_is_rejected(self):
        r = self.upload("imagen.jpg", b"<html><script>alert(1)</script></html>", "image/jpeg")
        self.assertEqual(r.status_code, 400)

    def test_svg_with_script_is_rejected(self):
        svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
        self.assertEqual(self.upload("logo.svg", svg, "image/svg+xml").status_code, 400)

    def test_extension_must_match_content(self):
        self.assertEqual(self.upload("foto.jpg", png_bytes(), "image/jpeg").status_code, 400)

    @override_settings(MAX_UPLOAD_SIZE=10)
    def test_oversized_file_is_rejected(self):
        self.assertEqual(self.upload("foto.png", png_bytes(), "image/png").status_code, 400)

    def test_image_of_draft_hidden_from_anonymous(self):
        self.upload("foto.png", png_bytes(), "image/png")
        img = Image.objects.get()
        self.assertEqual(Client().get(reverse("articles:image", args=[img.pk])).status_code, 404)

    def test_other_author_cannot_upload_to_draft(self):
        c = self.client_for("autor2")
        f = SimpleUploadedFile("foto.png", png_bytes(), content_type="image/png")
        self.assertEqual(c.post(reverse("articles:upload", args=[self.draft.pk]), {"image": f}).status_code, 403)


class CsrfTests(BaseCMSTest):
    """RNF8 / Abuso 5."""

    def test_publish_without_token_is_rejected(self):
        c = self.client_for("editor1", enforce_csrf_checks=True)
        r = c.post(reverse("articles:publish", args=[self.draft.pk]), HTTP_ORIGIN="https://evil.example")
        self.assertEqual(r.status_code, 403)
        self.draft.refresh_from_db()
        self.assertFalse(self.draft.is_published)

    def test_delete_without_token_is_rejected(self):
        c = self.client_for("editor1", enforce_csrf_checks=True)
        self.assertEqual(c.post(reverse("articles:delete", args=[self.draft.pk])).status_code, 403)
        self.assertTrue(Article.objects.filter(pk=self.draft.pk).exists())

    def test_state_changing_views_reject_get(self):
        c = self.client_for("editor1")
        self.assertEqual(c.get(reverse("articles:publish", args=[self.draft.pk])).status_code, 405)


class FunctionalFlowTests(BaseCMSTest):
    """Flujo completo RF2/RF3/RF6: crear, editar, publicar y consultar."""

    def test_full_flow(self):
        author = self.client_for("autor1")
        r = author.post(reverse("articles:create"), {"title": "Mi artículo", "category": self.cat.pk, "body": "<p>texto</p>"})
        self.assertEqual(r.status_code, 302)
        art = Article.objects.get(title="Mi artículo")
        self.assertEqual(art.status, Article.DRAFT)
        self.assertNotContains(Client().get(reverse("articles:list")), "Mi artículo")
        editor = self.client_for("editor1")
        self.assertEqual(editor.post(reverse("articles:publish", args=[art.pk])).status_code, 302)
        r = Client().get(reverse("articles:list"), {"categoria": "noticias"})
        self.assertContains(r, "Mi artículo")

    def test_dashboard_lists_only_own_articles_for_author(self):
        Article.objects.create(title="De autor2", body="x", author=self.users["autor2"], category=self.cat)
        r = self.client_for("autor1").get(reverse("articles:dashboard"))
        self.assertContains(r, "Borrador de autor1")
        self.assertNotContains(r, "De autor2")

    def test_editor_manages_categories(self):
        c = self.client_for("editor1")
        self.assertEqual(c.post(reverse("articles:categories"), {"name": "Eventos", "slug": "eventos"}).status_code, 302)
        cat = Category.objects.get(slug="eventos")
        c.post(reverse("articles:category_delete", args=[cat.pk]))
        self.assertFalse(Category.objects.filter(slug="eventos").exists())

    def test_admin_users_page(self):
        self.assertEqual(self.client_for("admin1").get(reverse("articles:users")).status_code, 200)
        self.assertEqual(self.client_for("editor1").get(reverse("articles:users")).status_code, 403)


class BusinessLimitsTests(BaseCMSTest):
    @override_settings(MAX_ARTICLES_PER_HOUR=2)
    def test_article_creation_rate_limit(self):
        ArticleService.create(self.users["autor1"], None, "Uno", "<p>x</p>", self.cat)  # + el borrador inicial = 2
        with self.assertRaises(PermissionDenied):
            ArticleService.create(self.users["autor1"], None, "Dos", "<p>x</p>", self.cat)
        self.assertTrue(SecurityEvent.objects.filter(event_type="rate_limited").exists())

    def test_rejected_method_is_logged(self):
        self.client_for("editor1").get(reverse("articles:delete", args=[self.draft.pk]))
        self.assertTrue(SecurityEvent.objects.filter(event_type="method_rejected").exists())

    def test_role_change_notifies_user(self):
        from django.core import mail
        UserRoleService.assign_role(self.users["admin1"], None, self.users["autor1"].pk, "Editor", "Clave-de-prueba-2026")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("rol", mail.outbox[0].subject)
