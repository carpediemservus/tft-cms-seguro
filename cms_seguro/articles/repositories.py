"""Capa de repositorio: único punto de acceso a datos, siempre a través del ORM (RNF4)."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models import Q

from .models import Article, Category, Image


class ArticleRepository:
    @staticmethod
    def get_by_id(article_id):
        return Article.objects.select_related("author", "category").filter(pk=article_id).first()

    @staticmethod
    def list_published(category_slug=None, query=None):
        qs = Article.objects.select_related("author", "category").filter(status=Article.PUBLISHED)
        if category_slug:
            qs = qs.filter(category__slug=category_slug)
        if query:
            qs = qs.filter(Q(title__icontains=query) | Q(body__icontains=query))
        return qs.order_by("-published_at")

    @staticmethod
    def count_created_since(author, since):
        return Article.objects.filter(author=author, created__gte=since).count()

    @staticmethod
    def list_by_author(author):
        return Article.objects.select_related("category").filter(author=author)

    @staticmethod
    def list_all():
        return Article.objects.select_related("author", "category").all()

    @staticmethod
    def save(article):
        article.save()
        return article

    @staticmethod
    def delete(article):
        article.delete()


class CategoryRepository:
    @staticmethod
    def list_all():
        return Category.objects.all()

    @staticmethod
    def get_by_id(category_id):
        return Category.objects.filter(pk=category_id).first()

    @staticmethod
    def save(category):
        category.save()
        return category

    @staticmethod
    def in_use(category):
        return category.articles.exists()

    @staticmethod
    def delete(category):
        category.delete()


class ImageRepository:
    @staticmethod
    def get_by_id(image_id):
        return Image.objects.select_related("article").filter(pk=image_id).first()

    @staticmethod
    def save(image):
        image.save()
        return image


class UserRepository:
    @staticmethod
    def list_all():
        return get_user_model().objects.prefetch_related("groups").order_by("username")

    @staticmethod
    def get_by_id(user_id):
        return get_user_model().objects.filter(pk=user_id).first()

    @staticmethod
    def get_group(name):
        return Group.objects.filter(name=name).first()
