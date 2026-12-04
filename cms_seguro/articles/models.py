import uuid

from django.conf import settings
from django.db import models


class Category(models.Model):
    name = models.CharField("nombre", max_length=80, unique=True)
    slug = models.SlugField(max_length=80, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "categoría"

    def __str__(self):
        return self.name


class Article(models.Model):
    DRAFT = "draft"
    PUBLISHED = "published"
    STATUS = [(DRAFT, "Borrador"), (PUBLISHED, "Publicado")]

    title = models.CharField("título", max_length=200)
    body = models.TextField("cuerpo")  # se guarda ya filtrado (RNF5)
    status = models.CharField(max_length=10, choices=STATUS, default=DRAFT)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="articles")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="articles", verbose_name="categoría")
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created"]
        verbose_name = "artículo"
        permissions = [
            ("publish_article", "Puede publicar artículos"),
            ("change_any_article", "Puede editar artículos de otros usuarios"),
            ("delete_any_article", "Puede borrar artículos de otros usuarios"),
        ]

    def __str__(self):
        return self.title

    @property
    def is_published(self):
        return self.status == self.PUBLISHED


class Image(models.Model):
    """Imagen asociada a un artículo. Se guarda con un nombre aleatorio (RNF6)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="images")
    stored_name = models.CharField(max_length=64, unique=True)
    mime_type = models.CharField(max_length=32)
    size = models.PositiveIntegerField()
    uploaded = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["uploaded"]
        verbose_name = "imagen"
