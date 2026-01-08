from django.core.management.base import BaseCommand, CommandParser
from core.models import Department
import os


class Command(BaseCommand):
    help = "Creates a department non-interactively"

    def handle(self, *args, **options):
        if not Department.objects.filter(name=options["name"]).exists():
            Department.objects.create(
                name=options["name"],
            )
            self.stdout.write(
                self.style.SUCCESS(f"Department {options['name']} created successfully")
            )
        else:
            self.stdout.write(
                self.style.WARNING(f"Department {options['name']} already exists")
            )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "-n",
            "--name",
            # action="store_true",
            default=os.getenv("SUPERDEPARTMENT_NAME", "dep1"),
            # required=True,
        )
