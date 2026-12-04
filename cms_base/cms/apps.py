from django.apps import AppConfig
from django.db.models.signals import post_migrate


def ensure_roles(**kwargs):
    from django.contrib.auth.models import Group, Permission
    perms = {
        "Autor": ["add_article", "change_article", "delete_article"],
        "Editor": ["add_article", "change_article", "delete_article", "publish_article", "add_category"],
        "Administrador": ["add_article", "change_article", "delete_article", "publish_article", "add_category", "change_user"],
    }
    for role, codes in perms.items():
        g, _ = Group.objects.get_or_create(name=role)
        g.permissions.set(Permission.objects.filter(codename__in=codes))


class CmsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "cms"

    def ready(self):
        post_migrate.connect(ensure_roles, dispatch_uid="ensure_roles")
