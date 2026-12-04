"""Formularios: validación de todas las entradas en el servidor (RNF5, RNF6)."""
from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image as PILImage
from PIL import UnidentifiedImageError

from .models import Article, Category

# formato real detectado por Pillow -> (extensión guardada, tipo MIME servido, extensiones aceptadas)
ALLOWED_FORMATS = {
    "JPEG": ("jpg", "image/jpeg", {".jpg", ".jpeg"}),
    "PNG": ("png", "image/png", {".png"}),
    "WEBP": ("webp", "image/webp", {".webp"}),
}
MAX_PIXELS = 25_000_000


class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = ["title", "category", "body"]
        widgets = {"body": forms.Textarea(attrs={"rows": 12})}

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if len(title) < 3:
            raise ValidationError("El título es demasiado corto.")
        return title

    def clean_body(self):
        body = self.cleaned_data["body"]
        if len(body) > 50_000:
            raise ValidationError("El cuerpo supera la longitud máxima.")
        return body


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "slug"]


class ImageUploadForm(forms.Form):
    image = forms.FileField(label="Imagen (JPEG, PNG o WebP, máx. 2 MB)")

    def clean_image(self):
        upload = self.cleaned_data["image"]
        if upload.size > settings.MAX_UPLOAD_SIZE:
            raise ValidationError("El archivo supera el tamaño máximo.")
        name = upload.name.lower()
        if name.count(".") != 1:
            raise ValidationError("Nombre de archivo no permitido (doble extensión).")
        ext = "." + name.rsplit(".", 1)[-1]
        # El tipo se determina por el contenido, nunca por lo que declara el navegador.
        try:
            upload.seek(0)
            with PILImage.open(upload) as img:
                fmt = img.format
                if img.width * img.height > MAX_PIXELS:
                    raise ValidationError("La imagen es demasiado grande.")
                img.verify()
        except (UnidentifiedImageError, OSError, SyntaxError, PILImage.DecompressionBombError):
            raise ValidationError("El archivo no es una imagen válida.")
        if fmt not in ALLOWED_FORMATS:
            raise ValidationError("Formato de imagen no permitido.")
        stored_ext, mime, accepted = ALLOWED_FORMATS[fmt]
        if ext not in accepted:
            raise ValidationError("La extensión no coincide con el contenido del archivo.")
        upload.seek(0)
        return {"file": upload, "ext": stored_ext, "mime": mime, "size": upload.size}


class RoleForm(forms.Form):
    role = forms.ChoiceField(choices=[(r, r) for r in ("Autor", "Editor", "Administrador")], label="Rol")
    password = forms.CharField(widget=forms.PasswordInput, label="Tu contraseña", strip=False)
