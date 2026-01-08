from django.core.management.base import BaseCommand, CommandParser
from django.core.management import call_command
from django.contrib.auth import get_user_model
from core.models import Department
import os


class Command(BaseCommand):
    help = "Creates a user non-interactively"

    def handle(self, *args, **options):
        User = get_user_model()

        if not User.objects.filter(username=options["username"]).exists():
            Departments = Department.objects.filter(name=options["department"])
            if Departments.exists():
                if options["super"]:
                    User.objects.create_superuser(  # type: ignore
                        username=options["username"],
                        department=Departments.first(),
                        first_name=options["firstname"],
                        last_name=options["lastname"],
                        patronymic=options["patronymic"],
                        email="",
                        password=options["password"],
                        is_staff=True,
                    )
                else:
                    User.objects.create_user(  # type: ignore
                        username=options["username"],
                        department=Departments.first(),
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
            "-s", "--super", help="Супер-пользователь", action="store_true"
        )
        parser.add_argument(
            "-u",
            "--username",
        )
        parser.add_argument(
            "-p",
            "--password",
        )
        parser.add_argument(
            "-d",
            "--department",
        )
        parser.add_argument(
            "-f",
            "--firstname",
        )
        parser.add_argument(
            "-l",
            "--lastname",
        )
        parser.add_argument(
            "-t",
            "--patronymic",
        )
