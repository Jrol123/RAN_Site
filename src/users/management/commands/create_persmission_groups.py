from django.core.management.base import BaseCommand
from django.apps import apps
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
import re

from django.db.models.query import QuerySet


class Command(BaseCommand):
    help = "Создает группы с расширенным синтаксисом разрешений"

    # Расширенный синтаксис:
    # "app.model" - все разрешения для модели
    # "app.*" - все разрешения для приложения
    # "app.model:view" - только view для модели
    # "app.model:view,add" - view и add для модели
    # "app.*:view" - view для всех моделей приложения

    GROUP_CONFIGS = {
        "Ученый": {
            "permissions": [
                "conferences_presentations.*:*",
                "expertise.*:*",
                "field_study.*:*",
                "organizational_work.*:*",
                "publications.*:*",
                "reviews.*:*",
                "scientific_guidance.*:*",
                "teaching_activities.*:*",
                "core.author:add,change,delete",
                "core.grant:view",
                "core.journal:view",
                "core.journaltype:view",
                "core.journaltypelevel:view",
                "users.*:view",
                "reports.individualreport:*",
                "reports.cppsreport:*",
                "reports.cppsreport:CPPSArbitrary",
            ]
        },
        "Руководитель грантов": {
            "permissions": [
                "core.grant:*",  # Полный доступ к грантам
            ]
        },
        "Руководитель подразделения": {
            "permissions": [
                "conferences_presentations.*:*",
                "expertise.*:*",
                "field_study.*:*",
                "organizational_work.*:*",
                "publications.*:*",
                "reviews.*:*",
                "scientific_guidance.*:*",
                "teaching_activities.*:*",
                "users.*:view",
                "reports.*:*",
            ]
        },
        "Секретарь института": {
            "permissions": [
                "conferences_presentations.*:*",
                "expertise.*:*",
                "field_study.*:*",
                "organizational_work.*:*",
                "publications.*:*",
                "reviews.*:*",
                "scientific_guidance.*:*",
                "teaching_activities.*:*",
                "core.*:*",
                "users.*:*",
                "reports.*:*",
            ]
        },
    }

    # Маппинг коротких имен действий
    ACTION_MAP = {
        "*": ["add", "change", "delete", "view"],
        "crud": ["add", "change", "delete", "view"],
        "view": ["view"],
        "edit": ["change"],
        "create": ["add"],
        "delete": ["delete"],
    }

    def handle(self, *args, **kwargs):
        with transaction.atomic():
            for group_name, config in self.GROUP_CONFIGS.items():
                self.create_or_update_group(group_name, config)

            self.stdout.write(self.style.SUCCESS("Все группы созданы"))

    def create_or_update_group(self, group_name, config):
        group, created = Group.objects.get_or_create(name=group_name)

        if not created:
            group.permissions.clear()

        self.stdout.write(f"\n{'='*50}")
        self.stdout.write(f"Группа: {group_name}")
        self.stdout.write(f"{'='*50}")

        for permission_string in config["permissions"]:
            self.process_permission_string(group, permission_string)

        return group

    def process_permission_string(self, group, permission_string):
        """Парсит строку разрешения и добавляет разрешения"""

        # Парсинг строки: "app.model:actions" или "app.model"
        match = re.match(
            r"^([a-z_]+|\*)\.([a-z_]+|\*)(?::([a-z,]+|\*))?$", permission_string
        )

        if not match:
            self.stdout.write(
                self.style.ERROR(f"  ✗ Неверный формат: {permission_string}")
            )
            return

        app_label, model_name, actions_str = match.groups()
        actions_str = actions_str or "*"  # По умолчанию все действия

        # Получаем ContentType
        content_types = self.get_content_types(app_label, model_name)

        if not content_types:
            self.stdout.write(
                self.style.WARNING(f"  ⚠  Не найдено: {app_label}.{model_name}")
            )
            return

        # Получаем действия
        if "," in actions_str:
            actions = actions_str.split(",")
        else:
            actions = [actions_str]

        # Расширяем сокращения
        expanded_actions = []
        for action in actions:
            if action in self.ACTION_MAP:
                if model_name == "*":
                    for model in apps.get_app_config(app_label).get_models():
                        expanded_actions.extend(
                            [
                                " ".join(["Can", act, model._meta.verbose_name])  # type: ignore
                                for act in self.ACTION_MAP[action]
                            ]
                        )
                else:
                    expanded_actions.extend(
                        [
                            " ".join(
                                [
                                    "Can",
                                    act,
                                    apps.get_app_config(app_label)
                                    .get_model(model_name)
                                    ._meta.verbose_name,
                                ]
                            )  # type:ignore
                            for act in self.ACTION_MAP[action]
                        ]
                    )
            else:
                expanded_actions.append(action)

        # Добавляем разрешения
        added_count = 0
        for content_type in content_types:
            # self.stdout.write(
            #     f"Permissions: {Permission.objects.filter(content_type=content_type)}\nActions: {expanded_actions}"
            # )
            permissions = Permission.objects.filter(
                content_type=content_type, name__in=expanded_actions
            )

            if permissions:
                group.permissions.add(*permissions)
                added_count += len(permissions)

        # Логируем
        if model_name == "*":
            display_name = f"{app_label}.*"
        else:
            display_name = f"{app_label}.{model_name}"

        self.stdout.write(
            f"  ✓ {display_name}:{actions_str} ({added_count} разрешений)"
        )

    def get_content_types(
        self, app_label: str, model_name: str
    ) -> QuerySet[ContentType, ContentType]:
        """Получает ContentType по app_label и model_name"""

        filters = {}

        if app_label != "*":
            filters["app_label"] = app_label

        if model_name != "*":
            filters["model"] = model_name

        return ContentType.objects.filter(**filters)
