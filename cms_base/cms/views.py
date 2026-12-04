"""Línea base: mismas funciones, construida con prácticas habituales pero inseguras (apartado 4.3.1).

Defectos introducidos a propósito:
- consultas SQL construidas por concatenación;
- cuerpo del artículo mostrado sin filtrar ni escapar;
- permisos comprobados solo en la interfaz (las plantillas ocultan botones);
- subida de archivos sin validación, servida desde /media/;
- configuración de desarrollo por defecto (DEBUG=True, clave en el código, sin bloqueo de intentos).
"""
from django import forms
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group
from django.db import connection
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .models import Article, Category, Image


class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = ["title", "category", "body"]


class UploadForm(forms.Form):
    image = forms.FileField()


def article_list(request):
    q = request.GET.get("q", "")
    with connection.cursor() as cur:
        cur.execute(
            "SELECT a.id, a.title, c.name FROM cms_article a JOIN cms_category c ON a.category_id = c.id "
            "WHERE a.status = 'published' AND a.title LIKE '%" + q + "%'"
        )
        rows = cur.fetchall()
    return render(request, "cms/list.html", {"rows": rows, "query": q})


def article_detail(request, pk):
    with connection.cursor() as cur:
        cur.execute("SELECT id FROM cms_article WHERE id = " + str(pk))
        row = cur.fetchone()
    if not row:
        return render(request, "cms/404.html", status=404)
    article = Article.objects.get(pk=row[0])
    return render(request, "cms/detail.html", {"article": article})


@login_required
def dashboard(request):
    return render(request, "cms/dashboard.html", {"articles": Article.objects.filter(author=request.user)})


@login_required
def article_create(request):
    form = ArticleForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        a = form.save(commit=False)
        a.author = request.user
        a.save()
        return redirect("edit", pk=a.pk)
    return render(request, "cms/form.html", {"form": form})


@login_required
def article_edit(request, pk):
    article = get_object_or_404(Article, pk=pk)
    form = ArticleForm(request.POST or None, instance=article)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("detail", pk=pk)
    return render(request, "cms/form.html", {"form": form, "article": article, "upload_form": UploadForm()})


@login_required
def article_upload(request, pk):
    article = get_object_or_404(Article, pk=pk)
    form = UploadForm(request.POST, request.FILES)
    if form.is_valid():
        Image.objects.create(article=article, file=form.cleaned_data["image"])
    return redirect("edit", pk=pk)


@login_required
def article_publish(request, pk):
    article = get_object_or_404(Article, pk=pk)
    article.status = "published"
    article.published_at = timezone.now()
    article.save()
    return redirect("detail", pk=pk)


@login_required
def article_delete(request, pk):
    get_object_or_404(Article, pk=pk).delete()
    return redirect("dashboard")


@login_required
def categories(request):
    if request.method == "POST":
        Category.objects.create(name=request.POST["name"], slug=request.POST["slug"])
    return render(request, "cms/categories.html", {"categories": Category.objects.all()})


@login_required
def user_role(request, pk):
    from django.contrib.auth.models import User
    user = get_object_or_404(User, pk=pk)
    user.groups.set([Group.objects.get(name=request.POST["role"])])
    return redirect("dashboard")


def register(request):
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        user.groups.add(Group.objects.get(name="Autor"))
        return redirect("login")
    return render(request, "registration/register.html", {"form": form})
