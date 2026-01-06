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
            username=os.getenv("SUPERUSER_USERNAME", "admin")
        ).exists():
            call_command("create_super_department")
            User.objects.create_superuser(
                username=os.getenv("SUPERUSER_USERNAME", "admin"),
                department=Department.objects.filter(
                    name=os.getenv("SUPERDEPARTMENT_NAME", "dep1")
                ).first(),
                first_name=os.getenv("SUPERUSER_FIRSTNAME"),
                last_name=os.getenv("SUPERUSER_LASTNAME"),
                patronymic=os.getenv("SUPERUSER_PATRONYMIC"),
                email=os.getenv("SUPERUSER_EMAIL", ""),
                password=os.getenv("SUPERUSER_PASSWORD", "123"),
            )
            self.stdout.write(self.style.SUCCESS("Superuser created successfully"))
        else:
            self.stdout.write(self.style.WARNING("Superuser already exists"))
