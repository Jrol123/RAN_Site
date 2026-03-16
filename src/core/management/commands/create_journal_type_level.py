from django.core.management.base import BaseCommand, CommandParser
from core.models import JournalType, JournalTypeLevel
import os


class Command(BaseCommand):
    help = "Creates a journal type non-interactively"

    def handle(self, *args, **options):
        found_jt = JournalType.objects.filter(name=options["journal_type"]).first()
        if not found_jt:
            self.stdout.write(
                self.style.WARNING(f"Journal type {options['journal_type']} not found")
            )
        else:
            if not JournalTypeLevel.objects.filter(
                name=options["name"], journal_type=found_jt
            ).exists():
                JournalTypeLevel.objects.create(
                    name=options["name"], journal_type=found_jt, order=int(options["order"])
                )
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Journal type level {options['name']} for journal type {options['journal_type']} created successfully"
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        f"Journal type level {options['name']} for journal type {options['journal_type']} already exists"
                    )
                )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "-j",
            "--journal_type",
        )
        parser.add_argument(
            "-n",
            "--name",
            # action="store_true",
            # required=True,
        )
        parser.add_argument(
            "-o",
            "--order",
        )
