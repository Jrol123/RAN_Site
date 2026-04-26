from django.core.management.base import BaseCommand, CommandParser
from django.contrib.auth.models import Group
from django.contrib.auth import get_user_model
from core.models import Department


class Command(BaseCommand):
    help = "Неинтерактивное создание пользователя"

    def handle(self, *args, **options):
        User = get_user_model()

        if not User.objects.filter(username=options["username"]).exists():
            Departments = Department.objects.filter(name=options["department"])
            if Departments.exists():
                if options["super"]:
                    user = User.objects.create_superuser(  # type: ignore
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
                    user = User.objects.create_user(  # type: ignore
                        username=options["username"],
                        department=Departments.first(),
                        first_name=options["firstname"],
                        last_name=options["lastname"],
                        patronymic=options["patronymic"],
                        email="",
                        password=options["password"],
                        is_staff=True,
                    )

                    for group_name in options["groups"]:
                        try:
                            group = Group.objects.get(name=group_name)
                            user.groups.add(group)
                            self.stdout.write(
                                f"Назначена группа '{group_name}' пользователю '{options['username']}'"
                            )
                        except Group.DoesNotExist:
                            self.stdout.write(
                                self.style.WARNING(
                                    f"Группа '{group_name}' не найдена для пользователя '{options['username']}'"
                                )
                            )
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Пользователь {options['username']} успешно создан."
                    )
                )
            else:
                self.stdout.write(
                    self.style.ERROR(
                        f"Подразделение {options['department']} не существует!"
                    )
                )
        else:
            self.stdout.write(
                self.style.WARNING(f"Пользователь {options['username']} уже существует")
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
        parser.add_argument("-g", "--groups", nargs="*")
