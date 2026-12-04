from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from cms import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cuenta/entrar/", auth_views.LoginView.as_view(), name="login"),
    path("cuenta/salir/", auth_views.LogoutView.as_view(), name="logout"),
    path("cuenta/registro/", views.register, name="register"),
    path("", views.article_list, name="list"),
    path("articulos/<int:pk>/", views.article_detail, name="detail"),
    path("panel/", views.dashboard, name="dashboard"),
    path("articulos/nuevo/", views.article_create, name="create"),
    path("articulos/<int:pk>/editar/", views.article_edit, name="edit"),
    path("articulos/<int:pk>/imagen/", views.article_upload, name="upload"),
    path("articulos/<int:pk>/publicar/", views.article_publish, name="publish"),
    path("articulos/<int:pk>/borrar/", views.article_delete, name="delete"),
    path("categorias/", views.categories, name="categories"),
    path("usuarios/<int:pk>/rol/", views.user_role, name="user_role"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
