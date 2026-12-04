"""Crea usuarios y contenidos ficticios para las pruebas. Las contraseñas se leen del entorno."""
import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.utils import timezone

from articles.models import Article, Category


class Command(BaseCommand):
    help = "Carga datos ficticios de demostración"

    def handle(self, *args, **options):
        password = os.environ["DEMO_PASSWORD"]
        User = get_user_model()
        users = {}
        for username, role in [("autor1", "Autor"), ("autor2", "Autor"), ("editor1", "Editor"), ("admin1", "Administrador")]:
            user, created = User.objects.get_or_create(username=username, defaults={"email": f"{username}@example.com"})
            if created:
                user.set_password(password)
                user.is_staff = role == "Administrador"
                user.save()
            user.groups.set([Group.objects.get(name=role)])
            users[username] = user
        news, _ = Category.objects.get_or_create(slug="noticias", defaults={"name": "Noticias"})
        Category.objects.get_or_create(slug="eventos", defaults={"name": "Eventos"})
        Article.objects.get_or_create(
            title="Bienvenida", defaults={
                "body": "<p>Primer artículo publicado.</p>", "author": users["editor1"], "category": news,
                "status": Article.PUBLISHED, "published_at": timezone.now(),
            })
        Article.objects.get_or_create(
            title="Borrador privado de autor1", defaults={
                "body": "<p>Contenido confidencial en borrador.</p>", "author": users["autor1"], "category": news,
            })
        self.stdout.write(self.style.SUCCESS("Datos de demostración cargados"))
