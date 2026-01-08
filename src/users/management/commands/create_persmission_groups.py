from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.db import transaction


class Command(BaseCommand):
    help = "Создает стандартные группы пользователей с соответствующими разрешениями"

    GROUP_CONFIGS = {
        "Ученые": {
            "description": "Могут смотреть только свои результаты",
            "permissions": [
                # Просмотр публикаций
                ("view_publication", "publications", "publication"),
                ("view_article", "publications", "article"),
                ("view_monograph", "publications", "monograph"),
                ("view_collection", "publications", "collection"),
                ("view_fieldresearchreport", "publications", "fieldresearchreport"),
                # Просмотр выступлений
                (
                    "view_conferencepresentation",
                    "conferences_presentations",
                    "conferencepresentation",
                ),
                ("view_presentation", "conferences_presentations", "presentation"),
                # Просмотр своих данных
                ("view_author", "core", "author"),
                ("view_employee", "core", "employee"),
                # Запрещено
                # - добавлять/изменять гранты
                # - просматривать чужие данные
            ],
        },
        "Руководители грантов": {
            "description": "Могут смотреть и добавлять гранты",
            "permissions": [
                # Полный доступ к грантам
                ("view_grant", "core", "grant"),
                ("add_grant", "core", "grant"),
                ("change_grant", "core", "grant"),
                ("delete_grant", "core", "grant"),
            ],
        },
        "Руководители департаментов": {
            "description": "Могут смотреть результаты сотрудников своего департамента",
            "permissions": [
                # Полный просмотр публикаций
                ("view_publication", "publications", "publication"),
                ("view_article", "publications", "article"),
                ("view_monograph", "publications", "monograph"),
                ("view_collection", "publications", "collection"),
                ("view_fieldresearchreport", "publications", "fieldresearchreport"),
                # Полный просмотр выступлений
                (
                    "view_conferencepresentation",
                    "conferences_presentations",
                    "conferencepresentation",
                ),
                ("view_presentation", "conferences_presentations", "presentation"),
                # Просмотр сотрудников и департаментов
                ("view_employee", "core", "employee"),
                ("view_department", "core", "department"),
                ("view_author", "core", "author"),
                # Статистика и отчеты
                ("view_statistics", "core", "statistics"),
            ],
        },
        "Секретари института": {
            "description": "Полный доступ ко всем данным",
            "permissions": "all",  # Специальная метка для всех разрешений
        },
    }

    def handle(self, *args, **kwargs):
        with transaction.atomic():
            for group_name, config in self.GROUP_CONFIGS.items():
                self.create_or_update_group(group_name, config)

            self.stdout.write(
                self.style.SUCCESS("Все группы успешно созданы/обновлены")
            )

    def create_or_update_group(self, group_name, config):
        """Создает или обновляет группу с разрешениями"""

        group, created = Group.objects.get_or_create(name=group_name)

        if created:
            self.stdout.write(f"Создана группа: {group_name}")
        else:
            self.stdout.write(f"Группа уже существует: {group_name}")

        # Устанавливаем описание
        if config.get("description"):
            # В Django нет поля description у Group, можно использовать user-friendly имя
            # или создать кастомную модель GroupExtended
            pass

        # Очищаем существующие разрешения (опционально)
        if not created:
            group.permissions.clear()

        # Добавляем разрешения
        if config["permissions"] == "all":
            self.add_all_permissions(group)
        else:
            self.add_specific_permissions(group, config["permissions"])

        return group

    def add_specific_permissions(self, group, permissions_config):
        """Добавляет специфичные разрешения группе"""

        for codename, app_label, model_name in permissions_config:
            try:
                content_type = ContentType.objects.get(
                    app_label=app_label, model=model_name
                )

                permission = Permission.objects.get(
                    codename=codename, content_type=content_type
                )

                group.permissions.add(permission)
                self.stdout.write(
                    f"Добавлено разрешение: {codename} для {app_label}.{model_name}"
                )

            except ContentType.DoesNotExist:
                self.stdout.write(
                    self.style.WARNING(
                        f"ContentType не найден: {app_label}.{model_name}"
                    )
                )
            except Permission.DoesNotExist:
                self.stdout.write(
                    self.style.WARNING(
                        f"Разрешение не найдено: {codename} для {app_label}.{model_name}"
                    )
                )

    def add_all_permissions(self, group):
        """Добавляет все разрешения для указанных приложений"""

        # Определяем приложения, к которым даем доступ
        allowed_apps = [
            "publications",
            "conferences_presentations",
            "grants",
            "core",
            "auth",  # Для управления пользователями
        ]

        # Получаем все ContentType для разрешенных приложений
        content_types = ContentType.objects.filter(app_label__in=allowed_apps)

        # Получаем все разрешения для этих ContentType
        permissions = Permission.objects.filter(content_type__in=content_types)

        # Добавляем все разрешения группе
        group.permissions.add(*permissions)

        self.stdout.write(
            f"Добавлены ВСЕ разрешения для приложений: {', '.join(allowed_apps)}"
        )
