"""Vistas: reciben la petición, llaman al servicio y devuelven la respuesta. Sin lógica ni consultas."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from core.logging import log_security_event
from core.models import SecurityEvent

from .forms import ArticleForm, CategoryForm, ImageUploadForm, RoleForm
from .services import ArticleService, CategoryService, ImageService, UserRoleService


def article_list(request):
    category = request.GET.get("categoria")
    query = request.GET.get("q")
    return render(request, "articles/list.html", {
        "articles": ArticleService.list_published(category, query),
        "categories": CategoryService.list_all(),
        "current_category": category,
        "query": query or "",
    })


def article_detail(request, pk):
    article = ArticleService.get_visible(request.user, pk)
    return render(request, "articles/detail.html", {
        "article": article,
        "can_edit": ArticleService.can_edit(request.user, article),
    })


@login_required
def dashboard(request):
    return render(request, "articles/dashboard.html", {"articles": ArticleService.list_for_dashboard(request.user)})


@login_required
@require_http_methods(["GET", "POST"])
def article_create(request):
    form = ArticleForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        article = ArticleService.create(request.user, request, d["title"], d["body"], d["category"])
        messages.success(request, "Borrador creado.")
        return redirect("articles:edit", pk=article.pk)
    return render(request, "articles/form.html", {"form": form, "title": "Nuevo artículo"})


@login_required
@require_http_methods(["GET", "POST"])
def article_edit(request, pk):
    article = ArticleService.get_editable(request.user, request, pk)
    form = ArticleForm(request.POST or None, instance=article)
    upload_form = ImageUploadForm()
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        ArticleService.update(request.user, request, pk, d["title"], d["body"], d["category"])
        messages.success(request, "Artículo guardado.")
        return redirect("articles:detail", pk=pk)
    return render(request, "articles/form.html", {
        "form": form, "upload_form": upload_form, "article": article, "title": "Editar artículo",
    })


@login_required
@require_POST
def article_upload(request, pk):
    article = ArticleService.get_editable(request.user, request, pk)
    form = ImageUploadForm(request.POST, request.FILES)
    if form.is_valid():
        ImageService.add(request.user, request, pk, form.cleaned_data["image"])
        messages.success(request, "Imagen subida.")
        return redirect("articles:edit", pk=pk)
    log_security_event(SecurityEvent.UPLOAD_REJECTED, request.user.username, request,
                       "; ".join(form.errors.get("image", [])))
    return render(request, "articles/form.html", {
        "form": ArticleForm(instance=article), "upload_form": form, "article": article,
        "title": "Editar artículo",
    }, status=400)


@login_required
@require_POST
def article_publish(request, pk):
    ArticleService.publish(request.user, request, pk)
    messages.success(request, "Artículo publicado.")
    return redirect("articles:detail", pk=pk)


@login_required
@require_POST
def article_delete(request, pk):
    ArticleService.delete(request.user, request, pk)
    messages.success(request, "Artículo borrado.")
    return redirect("articles:dashboard")


def image_view(request, image_id):
    image, path = ImageService.get_for_view(request.user, image_id)
    response = FileResponse(open(path, "rb"), content_type=image.mime_type)
    response["Content-Disposition"] = f'inline; filename="{image.stored_name}"'
    return response


@login_required
@require_http_methods(["GET", "POST"])
def categories(request):
    form = CategoryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        CategoryService.create(request.user, request, form.cleaned_data["name"], form.cleaned_data["slug"])
        messages.success(request, "Categoría creada.")
        return redirect("articles:categories")
    return render(request, "articles/categories.html", {"form": form, "categories": CategoryService.list_all()})


@login_required
@require_POST
def category_delete(request, pk):
    if CategoryService.delete(request.user, request, pk):
        messages.success(request, "Categoría borrada.")
    else:
        messages.error(request, "La categoría tiene artículos y no se puede borrar.")
    return redirect("articles:categories")


@login_required
def users(request):
    return render(request, "articles/users.html", {
        "users": UserRoleService.list_users(request.user, request), "form": RoleForm(),
    })


@login_required
@require_POST
def user_role(request, pk):
    form = RoleForm(request.POST)
    if form.is_valid():
        UserRoleService.assign_role(request.user, request, pk, form.cleaned_data["role"], form.cleaned_data["password"])
        messages.success(request, "Rol actualizado.")
    else:
        messages.error(request, "Datos no válidos.")
    return redirect("articles:users")
