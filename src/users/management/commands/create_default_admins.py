from django.core.management.base import BaseCommand
from django.core.management import call_command
import os


class Command(BaseCommand):
    def handle(self, *args, **options):
        call_command(
            "create_super_department", name=os.getenv("SUPERDEPARTMENT_NAME", "dep1")
        )
        call_command(
            "create_superuser",
            username=os.getenv("SUPERUSER_USERNAME", "admin"),
            password=os.getenv("SUPERUSER_PASSWORD", "123"),
            department=os.getenv("SUPERDEPARTMENT_NAME", "dep1"),
            firstname=os.getenv("SUPERUSER_FIRSTNAME"),
            lastname=os.getenv("SUPERUSER_LASTNAME"),
            patronymic=os.getenv("SUPERUSER_PATRONYMIC"),
        )
        call_command(
            "create_superuser",
            username=os.getenv("SUPERUSER_S_USERNAME", "notadmin"),
            password=os.getenv("SUPERUSER_S_PASSWORD", "123"),
            department=os.getenv("SUPERDEPARTMENT_NAME", "dep1"),
            firstname=os.getenv("SUPERUSER_S_FIRSTNAME"),
            lastname=os.getenv("SUPERUSER_S_LASTNAME"),
            patronymic=os.getenv("SUPERUSER_S_PATRONYMIC"),
        )
