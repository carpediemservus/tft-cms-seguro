import os

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.utils import timezone

from cms.models import Article, Category


class Command(BaseCommand):
    def handle(self, *args, **options):
        password = os.environ["DEMO_PASSWORD"]
        users = {}
        for username, role in [("autor1", "Autor"), ("autor2", "Autor"), ("editor1", "Editor"), ("admin1", "Administrador")]:
            u, created = User.objects.get_or_create(username=username)
            if created:
                u.set_password(password)
                u.save()
            u.groups.set([Group.objects.get(name=role)])
            users[username] = u
        news, _ = Category.objects.get_or_create(slug="noticias", defaults={"name": "Noticias"})
        Article.objects.get_or_create(title="Bienvenida", defaults={"body": "<p>Primer artículo publicado.</p>",
            "author": users["editor1"], "category": news, "status": "published", "published_at": timezone.now()})
        Article.objects.get_or_create(title="Borrador privado de autor1", defaults={
            "body": "<p>Contenido confidencial en borrador.</p>", "author": users["autor1"], "category": news})
        self.stdout.write("ok")
