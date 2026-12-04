from django.contrib import messages
from django.contrib.auth.views import PasswordChangeView
from django.urls import reverse_lazy

from core.logging import log_security_event
from core.notifications import notify_user
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .forms import RegistrationForm
from .services import RegistrationService


@require_http_methods(["GET", "POST"])
def register(request):
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        RegistrationService.register(form)
        messages.success(request, "Cuenta creada. Ya puedes iniciar sesión.")
        return redirect("login")
    return render(request, "registration/register.html", {"form": form})


class NotifyingPasswordChangeView(PasswordChangeView):
    success_url = reverse_lazy("password_change_done")

    def form_valid(self, form):
        response = super().form_valid(form)
        log_security_event("password_changed", self.request.user.username, self.request)
        notify_user(self.request.user, "Tu contraseña ha cambiado",
                    "Se ha cambiado la contraseña de tu cuenta. Si no has sido tú, avisa al equipo de seguridad.")
        return response


def privacy(request):
    return render(request, "privacy.html")
