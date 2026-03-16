from django.core.management.base import BaseCommand, CommandParser
from core.models import JournalType
import os


class Command(BaseCommand):
    help = "Creates a journal type non-interactively"

    def handle(self, *args, **options):
        if not JournalType.objects.filter(name=options["name"]).exists():
            JournalType.objects.create(
                name=options["name"],
            )
            self.stdout.write(
                self.style.SUCCESS(f"Journal type {options['name']} created successfully")
            )
        else:
            self.stdout.write(
                self.style.WARNING(f"Journal type {options['name']} already exists")
            )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "-n",
            "--name",
            # action="store_true",
            # required=True,
        )
