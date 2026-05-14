from django.core.management.base import BaseCommand, CommandParser
from core.models import JournalType, JournalTypeLevel


class Command(BaseCommand):
    help = "Неинтерактивное создание уровня журнала"

    def handle(self, *args, **options):
        found_jt = JournalType.objects.filter(name=options["journal_type"]).first()
        if not found_jt:
            self.stdout.write(
                self.style.WARNING(f"База журнала {options['journal_type']} не найдена")
            )
        else:
            if not JournalTypeLevel.objects.filter(
                name=options["name"], journal_type=found_jt
            ).exists():
                JournalTypeLevel.objects.create(
                    name=options["name"],
                    journal_type=found_jt,
                    order=int(options["order"]),
                )
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Уровень журнала {options['name']} для базы {options['journal_type']} успешно создан"
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        f"Уровень журнала {options['name']} для базы {options['journal_type']} уже существует"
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
