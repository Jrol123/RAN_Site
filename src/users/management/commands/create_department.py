from django.core.management.base import BaseCommand, CommandParser
from core.models import Department
import os


class Command(BaseCommand):
    help = "Неинтерактивно создаёт подразделение"

    def handle(self, *args, **options):
        if not Department.objects.filter(name=options["name"]).exists():
            Department.objects.create(
                name=options["name"],
            )
            self.stdout.write(
                self.style.SUCCESS(f"Подразделение {options['name']} успешно создано")
            )
        else:
            self.stdout.write(
                self.style.WARNING(f"Подразделение {options['name']} уже существует")
            )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "-n",
            "--name",
            # action="store_true",
            default=os.getenv("SUPERDEPARTMENT_NAME", "dep1"),
            # required=True,
        )
