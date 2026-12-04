from django.urls import path

from . import views

app_name = "articles"

urlpatterns = [
    path("", views.article_list, name="list"),
    path("articulos/<int:pk>/", views.article_detail, name="detail"),
    path("panel/", views.dashboard, name="dashboard"),
    path("articulos/nuevo/", views.article_create, name="create"),
    path("articulos/<int:pk>/editar/", views.article_edit, name="edit"),
    path("articulos/<int:pk>/imagen/", views.article_upload, name="upload"),
    path("articulos/<int:pk>/publicar/", views.article_publish, name="publish"),
    path("articulos/<int:pk>/borrar/", views.article_delete, name="delete"),
    path("imagenes/<uuid:image_id>/", views.image_view, name="image"),
    path("categorias/", views.categories, name="categories"),
    path("categorias/<int:pk>/borrar/", views.category_delete, name="category_delete"),
    path("usuarios/", views.users, name="users"),
    path("usuarios/<int:pk>/rol/", views.user_role, name="user_role"),
]
