from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from accounts.views import NotifyingPasswordChangeView, privacy, register

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cuenta/entrar/", auth_views.LoginView.as_view(), name="login"),
    path("cuenta/salir/", auth_views.LogoutView.as_view(), name="logout"),
    path("cuenta/registro/", register, name="register"),
    path("cuenta/clave/", NotifyingPasswordChangeView.as_view(), name="password_change"),
    path("cuenta/clave/hecho/", auth_views.PasswordChangeDoneView.as_view(), name="password_change_done"),
    path("privacidad/", privacy, name="privacy"),
    path("", include("articles.urls")),
]
