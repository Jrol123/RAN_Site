from django.core.management.base import BaseCommand
from core.models import Department
import os


class Command(BaseCommand):
    help = "Creates a department non-interactively"

    def handle(self, *args, **options):
        if not Department.objects.filter(
            name=os.getenv("SUPERDEPARTMENT_NAME", "dep1")
        ).exists():
            Department.objects.create(
                name=os.getenv("SUPERDEPARTMENT_NAME", "dep1"),
            )
            self.stdout.write(self.style.SUCCESS("Department created successfully"))
        else:
            self.stdout.write(self.style.WARNING("Department already exists"))
