"""Definición de roles con mínimo privilegio (RNF3)."""
from django.contrib.auth.models import Group, Permission

ROLE_PERMISSIONS = {
    "Autor": [
        "articles.add_article", "articles.change_article", "articles.delete_article",
        "articles.view_article", "articles.add_image",
    ],
    "Editor": [
        "articles.add_article", "articles.change_article", "articles.delete_article",
        "articles.view_article", "articles.add_image",
        "articles.publish_article", "articles.change_any_article", "articles.delete_any_article",
        "articles.add_category", "articles.change_category", "articles.delete_category",
    ],
    "Administrador": [
        "articles.add_article", "articles.change_article", "articles.delete_article",
        "articles.view_article", "articles.add_image",
        "articles.publish_article", "articles.change_any_article", "articles.delete_any_article",
        "articles.add_category", "articles.change_category", "articles.delete_category",
        "auth.view_user", "auth.change_user", "core.view_securityevent",
    ],
}


def ensure_roles(**kwargs):
    for role, perms in ROLE_PERMISSIONS.items():
        group, _ = Group.objects.get_or_create(name=role)
        objs = []
        for code in perms:
            app_label, codename = code.split(".")
            perm = Permission.objects.filter(content_type__app_label=app_label, codename=codename).first()
            if perm:
                objs.append(perm)
        group.permissions.set(objs)
