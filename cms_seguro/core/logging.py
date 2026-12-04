"""Registro de eventos de seguridad (RNF9)."""
import logging

from .models import SecurityEvent

security_logger = logging.getLogger("security")


def client_ip(request):
    return request.META.get("REMOTE_ADDR") if request is not None else None


def log_security_event(event_type, username="", request=None, detail=""):
    username = (username or "anónimo")[:150]
    detail = str(detail)[:255]
    ip = client_ip(request)
    security_logger.info("event=%s user=%s ip=%s detail=%s", event_type, username, ip, detail)
    SecurityEvent.objects.create(event_type=event_type, username=username, ip=ip, detail=detail)
