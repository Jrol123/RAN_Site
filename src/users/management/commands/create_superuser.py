from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
import os


class Command(BaseCommand):
    help = "Creates a superuser non-interactively"

    def handle(self, *args, **options):
        User = get_user_model()

        if not User.objects.filter(
            username=os.getenv("SUPERUSER_USERNAME", "admin")
        ).exists():
            User.objects.create_superuser(
                username=os.getenv("SUPERUSER_USERNAME", "admin"),
                email=os.getenv("SUPERUSER_EMAIL", ""),
                password=os.getenv("SUPERUSER_PASSWORD", "123"),
            )
            self.stdout.write(self.style.SUCCESS("Superuser created successfully"))
        else:
            self.stdout.write(self.style.WARNING("Superuser already exists"))
