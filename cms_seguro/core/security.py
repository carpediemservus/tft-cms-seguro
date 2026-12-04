"""Controles transversales: cabeceras HTTP y filtrado de HTML."""
import nh3
from django.utils.cache import patch_cache_control

CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; "
    "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
)


class SecurityHeadersMiddleware:
    """Añade las cabeceras que Django no envía por sí mismo (RNF7)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault("Content-Security-Policy", CSP)
        response.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        # Los métodos HTTP no admitidos se registran (ASVS V14.5.1)
        if response.status_code == 405:
            from .logging import log_security_event
            log_security_event("method_rejected", getattr(getattr(request, "user", None), "username", ""),
                               request, f"{request.method} {request.path}"[:255])
        # Las páginas de usuarios autenticados no se guardan en caché (ASVS V8.2.1)
        if getattr(request, "user", None) is not None and request.user.is_authenticated:
            patch_cache_control(response, no_store=True, private=True)
        return response


# Lista blanca de etiquetas y atributos para el cuerpo de los artículos (RNF5)
ALLOWED_TAGS = {"p", "br", "strong", "em", "ul", "ol", "li", "a", "h2", "h3", "blockquote", "code", "pre"}
ALLOWED_ATTRIBUTES = {"a": {"href", "title"}}


def sanitize_html(value: str) -> str:
    return nh3.clean(
        value,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        url_schemes={"http", "https", "mailto"},
        link_rel="noopener noreferrer nofollow",
    )
