from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.contrib.auth import get_user_model
from core.models import Department
import os


class Command(BaseCommand):
    help = "Creates a superuser non-interactively"

    def handle(self, *args, **options):
        User = get_user_model()

        if not User.objects.filter(
            username=os.getenv("SUPERUSER_S_USERNAME", "notadmin")
        ).exists():
            call_command("create_super_department")
            User.objects.create_superuser(
                username=os.getenv("SUPERUSER_S_USERNAME", "notadmin"),
                first_name=os.getenv("SUPERUSER_S_FIRSTNAME", ""),
                last_name=os.getenv("SUPERUSER_S_LASTNAME", ""),
                patronymic=os.getenv("SUPERUSER_S_PATRONYMIC", ""),
                department=Department.objects.filter(
                    name=os.getenv("SUPERDEPARTMENT_NAME", "dep1")
                ).first(),
                email=os.getenv("SUPERUSER_S_EMAIL", ""),
                password=os.getenv("SUPERUSER_S_PASSWORD", "123"),
            )
            self.stdout.write(self.style.SUCCESS("Second superuser created successfully"))
        else:
            self.stdout.write(self.style.WARNING("Second superuser already exists"))
