"""Capa de servicios: lógica de negocio y autorización con denegación por defecto (RNF3)."""
import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.http import Http404
from datetime import timedelta

from django.utils import timezone

from core.logging import log_security_event
from core.notifications import notify_user
from core.models import SecurityEvent
from core.security import sanitize_html

from .models import Article, Category, Image
from .repositories import ArticleRepository, CategoryRepository, ImageRepository, UserRepository

ROLES = ("Autor", "Editor", "Administrador")


def _deny(user, request, detail):
    log_security_event(SecurityEvent.ACCESS_DENIED, getattr(user, "username", ""), request, detail)
    raise PermissionDenied(detail)


def _require(user, perm, request, detail):
    if not (user.is_authenticated and user.has_perm(perm)):
        _deny(user, request, detail)


class ArticleService:
    # --- Lectura pública -------------------------------------------------
    @staticmethod
    def list_published(category_slug=None, query=None):
        return ArticleRepository.list_published(category_slug, (query or "").strip()[:100] or None)

    @staticmethod
    def get_visible(user, article_id):
        article = ArticleRepository.get_by_id(article_id)
        if article is None:
            raise Http404
        if article.is_published or ArticleService.can_edit(user, article):
            return article
        raise Http404  # un borrador ajeno no se revela

    # --- Reglas de autorización -----------------------------------------
    @staticmethod
    def can_edit(user, article):
        if not user.is_authenticated:
            return False
        if user.has_perm("articles.change_any_article"):
            return True
        return (
            user.has_perm("articles.change_article")
            and article.author_id == user.id
            and article.status == Article.DRAFT
        )

    @staticmethod
    def can_delete(user, article):
        if not user.is_authenticated:
            return False
        if user.has_perm("articles.delete_any_article"):
            return True
        return (
            user.has_perm("articles.delete_article")
            and article.author_id == user.id
            and article.status == Article.DRAFT
        )

    # --- Operaciones -----------------------------------------------------
    @staticmethod
    def list_for_dashboard(user):
        if user.has_perm("articles.change_any_article"):
            return ArticleRepository.list_all()
        return ArticleRepository.list_by_author(user)

    @staticmethod
    def create(user, request, title, body, category):
        _require(user, "articles.add_article", request, "crear artículo sin permiso")
        since = timezone.now() - timedelta(hours=1)
        if ArticleRepository.count_created_since(user, since) >= settings.MAX_ARTICLES_PER_HOUR:
            log_security_event(SecurityEvent.RATE_LIMITED, user.username, request, "creación de artículos")
            raise PermissionDenied("límite de artículos por hora")
        article = Article(title=title, body=sanitize_html(body), category=category, author=user)
        return ArticleRepository.save(article)

    @staticmethod
    def get_editable(user, request, article_id):
        article = ArticleRepository.get_by_id(article_id)
        if article is None:
            raise Http404
        if not ArticleService.can_edit(user, article):
            _deny(user, request, f"editar artículo {article_id}")
        return article

    @staticmethod
    def update(user, request, article_id, title, body, category):
        article = ArticleService.get_editable(user, request, article_id)
        article.title = title
        article.body = sanitize_html(body)
        article.category = category
        return ArticleRepository.save(article)

    @staticmethod
    def publish(user, request, article_id):
        _require(user, "articles.publish_article", request, f"publicar artículo {article_id}")
        article = ArticleRepository.get_by_id(article_id)
        if article is None:
            raise Http404
        article.status = Article.PUBLISHED
        article.published_at = timezone.now()
        ArticleRepository.save(article)
        log_security_event(SecurityEvent.ARTICLE_PUBLISHED, user.username, request, f"artículo {article.pk}")
        return article

    @staticmethod
    def delete(user, request, article_id):
        article = ArticleRepository.get_by_id(article_id)
        if article is None:
            raise Http404
        if not ArticleService.can_delete(user, article):
            _deny(user, request, f"borrar artículo {article_id}")
        for image in article.images.all():
            ImageService.remove_file(image)
        ArticleRepository.delete(article)


class ImageService:
    @staticmethod
    def add(user, request, article_id, validated):
        """`validated` procede de ImageUploadForm: tipo real, extensión y tamaño ya comprobados."""
        article = ArticleService.get_editable(user, request, article_id)
        stored_name = f"{uuid.uuid4().hex}.{validated['ext']}"
        settings.UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
        path = settings.UPLOAD_ROOT / stored_name
        with open(path, "wb") as fh:
            for chunk in validated["file"].chunks():
                fh.write(chunk)
        image = Image(article=article, stored_name=stored_name, mime_type=validated["mime"], size=validated["size"])
        return ImageRepository.save(image)

    @staticmethod
    def get_for_view(user, image_id):
        image = ImageRepository.get_by_id(image_id)
        if image is None:
            raise Http404
        ArticleService.get_visible(user, image.article_id)  # misma regla que el artículo
        return image, settings.UPLOAD_ROOT / image.stored_name

    @staticmethod
    def remove_file(image):
        path = Path(settings.UPLOAD_ROOT) / image.stored_name
        if path.is_file():
            path.unlink()


class CategoryService:
    @staticmethod
    def list_all():
        return CategoryRepository.list_all()

    @staticmethod
    def create(user, request, name, slug):
        _require(user, "articles.add_category", request, "crear categoría sin permiso")
        return CategoryRepository.save(Category(name=name, slug=slug))

    @staticmethod
    def delete(user, request, category_id):
        _require(user, "articles.delete_category", request, f"borrar categoría {category_id}")
        category = CategoryRepository.get_by_id(category_id)
        if category is None:
            raise Http404
        if CategoryRepository.in_use(category):
            return False
        CategoryRepository.delete(category)
        return True


class UserRoleService:
    @staticmethod
    def list_users(user, request):
        _require(user, "auth.change_user", request, "listar usuarios sin permiso")
        return UserRepository.list_all()

    @staticmethod
    def assign_role(user, request, target_id, role, current_password):
        _require(user, "auth.change_user", request, f"cambiar rol del usuario {target_id}")
        # Reautenticación antes de una operación sensible (ASVS V3.7.1)
        if not user.check_password(current_password or ""):
            _deny(user, request, "cambio de rol sin confirmar la contraseña")
        if role not in ROLES:
            raise PermissionDenied("rol no válido")
        target = UserRepository.get_by_id(target_id)
        if target is None:
            raise Http404
        if target.pk == user.pk:
            _deny(user, request, "intento de cambiar el propio rol")
        group = UserRepository.get_group(role)
        target.groups.clear()
        target.groups.add(group)
        target.is_staff = role == "Administrador"
        target.save(update_fields=["is_staff"])
        log_security_event(SecurityEvent.ROLE_CHANGED, user.username, request, f"{target.username} -> {role}")
        notify_user(target, "Tu rol en el CMS ha cambiado",
                    f"Un administrador ha cambiado tu rol a «{role}». Si no lo esperabas, avisa al equipo de seguridad.")
        return target
