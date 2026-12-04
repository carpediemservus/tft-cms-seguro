from django.contrib.auth.models import Group


class RegistrationService:
    DEFAULT_ROLE = "Autor"

    @staticmethod
    def register(form):
        user = form.save()
        group = Group.objects.filter(name=RegistrationService.DEFAULT_ROLE).first()
        if group:
            user.groups.add(group)
        return user
