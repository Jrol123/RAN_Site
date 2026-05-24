from django.core.management.base import BaseCommand, CommandParser
from core.models import JournalType


class Command(BaseCommand):
    help = "Неинтерактивное создание базы журнала"

    def handle(self, *args, **options):
        if not JournalType.objects.filter(name=options["name"]).exists():
            JournalType.objects.create(
                name=options["name"],
            )
            self.stdout.write(
                self.style.SUCCESS(f"База журнала {options['name']} успешно создана")
            )
        else:
            self.stdout.write(
                self.style.WARNING(f"База журнала {options['name']} уже существует")
            )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "-n",
            "--name",
            # action="store_true",
            # required=True,
        )
