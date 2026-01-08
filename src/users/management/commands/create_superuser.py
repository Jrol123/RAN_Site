from django.core.management.base import BaseCommand, CommandParser
from django.contrib.auth import get_user_model
from core.models import Department
import os


class Command(BaseCommand):
    help = "Creates a regular user non-interactively"

    def handle(self, *args, **options):
        User = get_user_model()

        if not User.objects.filter(username=options["username"]).exists():
            if Department.objects.filter(name=options["department"]).exists():
                User.objects.create_superuser(  # type: ignore
                    username=options["username"],
                    department=Department.objects.filter(
                        name=options["department"]
                    ).first(),
                    first_name=options["firstname"],
                    last_name=options["lastname"],
                    patronymic=options["patronymic"],
                    email="",
                    password=options["password"],
                    is_staff=True,
                )
                self.stdout.write(
                    self.style.SUCCESS(
                        f"User {options['username']} created successfully."
                    )
                )
            else:
                self.stdout.write(
                    self.style.ERROR(
                        f"Department {options['department']} doesn't exist!"
                    )
                )
        else:
            self.stdout.write(
                self.style.WARNING(f"User {options['username']} already exists")
            )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "-u",
            "--username",
            # action="store_true",
            default=os.getenv("SUPERUSER_USERNAME", "admin"),
        )
        parser.add_argument(
            "-p",
            "--password",
            # action="store_true",
            default=os.getenv("SUPERUSER_PASSWORD", "123"),
        )
        parser.add_argument(
            "-d",
            "--department",
            # action="store_true",
            default=os.getenv("SUPERDEPARTMENT_NAME", "dep1"),
        )
        parser.add_argument(
            "-f",
            "--firstname",
            # action="store_true",
            default=os.getenv("SUPERUSER_FIRSTNAME"),
        )
        parser.add_argument(
            "-l",
            "--lastname",
            # action="store_true",
            default=os.getenv("SUPERUSER_LASTNAME"),
        )
        parser.add_argument(
            "-t",
            "--patronymic",
            # action="store_true",
            default=os.getenv("SUPERUSER_PATRONYMIC"),
        )
