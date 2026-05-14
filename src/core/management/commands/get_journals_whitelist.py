import re

import requests
from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import Journal, JournalType, JournalTypeLevel, JournalTypeAssignment

WRITE_IDX = 1000
"""Писать статус `WRITE_IDX` раз"""

# =============================================================================
# Конфигурация источников
# -----------------------------------------------------------------------------
# Каждый ключ - имя JournalType.name, которое уже должно существовать в БД.
# Значение - словарь с правилами извлечения уровня из JSON-записи.
#
# Типы правил:
#   "field": str                – ключ в JSON, где лежит объект с полем "value" (булево)
#   "level_field_prefix": str   – префикс для поиска полей вида level_ГГГГ (для Белого списка)
#   "level_map": dict           – необязательный маппинг значение -> имя уровня
#                                 (если не указан, используется значение как строка)
#   "default_level": str        – имя уровня по умолчанию, когда value=True (для булевых баз)
# =============================================================================
BASE_CONFIG = {
    "Белый список": {
        "type": "year_level",  # особый тип обработки
        "level_field_prefix": "level_",  # ищем поля level_*
        "level_map": {1: "1", 2: "2", 3: "3", 4: "4"},  # значение -> имя уровня
    },
    "РИНЦ": {
        "type": "boolean",
        "field": "rsci",
        "default_level": "Входит в РИНЦ",
    },
    # Пример: WoS как булева база. Если появится JSON-поле "wos_cc" или аналогичное.
    # "Web of Science": {
    #     "type": "boolean",
    #     "field": "wos_cc",
    #     "default_level": "Индексируется",
    # },
    # ВАК – пока отсутствует в JSON, но если добавится, можно описать так:
    # "ВАК": {
    #     "type": "boolean",       # или "value" если появится поле с уровнями
    #     "field": "vak",
    #     "default_level": "Q1",   # или более сложная логика, если уровни будут внутри
    # },
}


class Command(BaseCommand):
    help = "Импорт/обновление журналов из JSON по URL (journalrank.rcsi.science)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--url",
            default="https://journalrank.rcsi.science/ru/record-sources/download/?dataType=Json",
            help="URL для загрузки JSON",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Только проверка, без сохранения в БД",
        )
        parser.add_argument(
            "--silent-run",
            action="store_true",
            help="Без оповещений о статусе во время обработки",
        )

    def handle(self, *args, **options):
        url = options["url"]
        dry_run = options["dry_run"]
        silent_run = options["silent_run"]

        self.stdout.write(f"Загружаем данные с {url} ...")
        try:
            response = requests.get(url, timeout=60)
            response.raise_for_status()
            data = response.json()
        except Exception as e:
            self.stderr.write(f"Ошибка загрузки JSON: {e}")
            return

        if not isinstance(data, list):
            self.stderr.write("Ожидался массив записей в JSON.")
            return

        self.stdout.write(f"Получено {len(data)} записей.")

        # Прогрев кеша JournalType и их уровней
        self.journal_type_cache = {}
        self.level_cache = {}  # (type_name, level_name) -> JournalTypeLevel

        stats = {
            "created": 0,
            "updated": 0,
            "skipped": 0,
            "assignments_added": 0,
            "assignments_removed": 0,
        }

        for idx, item in enumerate(data):
            with transaction.atomic():
                try:
                    journal = self._get_or_create_journal(item)
                except ValueError:
                    self.stderr.write(
                        f"Пропущена запись без ISSN: {item.get('title', '')}"
                    )
                    stats["skipped"] += 1
                    continue

                if not journal:
                    stats["skipped"] += 1
                    continue

                if journal._is_new:
                    stats["created"] += 1
                else:
                    stats["updated"] += 1

                for type_name, config in BASE_CONFIG.items():
                    try:
                        added, removed = self._process_base(
                            journal, item, type_name, config, dry_run
                        )
                        stats["assignments_added"] += added
                        stats["assignments_removed"] += removed
                    except Exception as e:
                        self.stderr.write(
                            f"Ошибка обработки базы '{type_name}' для журнала "
                            f"{journal.name} (ISSN {journal.issn}): {e}"
                        )

                if dry_run:
                    transaction.set_rollback(True)  # откат для предпросмотра
            if not silent_run and (idx + 1) % WRITE_IDX == 0:
                self.stdout.write(f"Обработана запись {idx + 1} из {len(data)} ...")
        self.stdout.write(
            f"Готово. Журналов создано: {stats['created']}, обновлено: {stats['updated']}, "
            f"пропущено: {stats['skipped']}. "
            f"Связей добавлено/обновлено: {stats['assignments_added']}, удалено: {stats['assignments_removed']}."
        )

    # -------------------------------------------------------------------------
    # Вспомогательные методы
    # -------------------------------------------------------------------------
    def _get_issn(self, item):
        """Возвращает первый ISSN из массива или None."""
        issns = item.get("issns", [])
        if not issns:
            return None
        return issns[0].strip()

    def _get_or_create_journal(self, item):
        """Находит или создаёт Journal по первому ISSN."""
        issn = self._get_issn(item)
        if not issn:
            raise ValueError("ISSN отсутствует")

        titles = item.get("title", [])
        name = titles[-1].strip() if titles else "Без названия"

        journal, created = Journal.objects.get_or_create(
            issn=issn,
            defaults={"name": name},
        )
        # Если журнал существовал, можно обновить название на актуальное
        if not created and journal.name != name:
            journal.name = name
            journal.save(update_fields=["name"])

        journal._is_new = created
        return journal

    def _get_journal_type(self, type_name):
        """Возвращает JournalType по имени (с кешированием)."""
        if type_name not in self.journal_type_cache:
            try:
                jt = JournalType.objects.get(name=type_name)
            except JournalType.DoesNotExist:
                raise ValueError(
                    f"JournalType с именем '{type_name}' не найден. Создайте его в админке."
                )
            self.journal_type_cache[type_name] = jt
        return self.journal_type_cache[type_name]

    def _get_level(self, journal_type_name, level_name):
        """Возвращает JournalTypeLevel по имени типа и имени уровня (кеш)."""
        key = (journal_type_name, level_name)
        if key not in self.level_cache:
            try:
                level = JournalTypeLevel.objects.get(
                    journal_type__name=journal_type_name,
                    name=level_name,
                )
            except JournalTypeLevel.DoesNotExist:
                raise ValueError(
                    f"Уровень '{level_name}' для базы '{journal_type_name}' не найден."
                )
            self.level_cache[key] = level
        return self.level_cache[key]

    def _process_base(self, journal, item, type_name, config, dry_run):
        """
        Обрабатывает одну базу для одного журнала.
        Возвращает (added, removed) – количество добавленных и удалённых связей.
        """
        level_name = None

        # --- Определяем уровень согласно типу правила ---
        if config["type"] == "year_level":
            # Белый список: ищем все поля level_ГГГГ, берём максимальный год
            level_value = self._get_latest_year_level(
                item, config["level_field_prefix"]
            )
            if level_value is not None:
                level_map = config.get("level_map", {})
                level_name = level_map.get(level_value, str(level_value))
        elif config["type"] == "boolean":
            field_data = item.get(config["field"], {})
            if isinstance(field_data, dict) and field_data.get("value") is True:
                level_name = config["default_level"]

        journal_type = self._get_journal_type(type_name)

        # Проверяем существующую связь
        try:
            assignment = JournalTypeAssignment.objects.get(
                journal=journal,
                journal_type=journal_type,
            )
            exists = True
        except JournalTypeAssignment.DoesNotExist:
            assignment = None
            exists = False

        added, removed = 0, 0

        if level_name is None:
            # Если уровня нет — удаляем старую связь, если была
            if exists:
                if not dry_run:
                    assignment.delete()
                removed = 1
        else:
            level_obj = self._get_level(type_name, level_name)
            if exists:
                # Обновляем, если уровень изменился
                if assignment.level_id != level_obj.pk:
                    if not dry_run:
                        assignment.level = level_obj
                        assignment.save(update_fields=["level"])
                    added = 1
            else:
                # Создаём новую связь
                if not dry_run:
                    JournalTypeAssignment.objects.create(
                        journal=journal,
                        journal_type=journal_type,
                        level=level_obj,
                    )
                added = 1

        return added, removed

    def _get_latest_year_level(self, item, prefix):
        """
        Ищет в item ключи, начинающиеся с prefix и содержащие год.
        Возвращает значение самого свежего года (int) или None.
        """
        year_pattern = re.compile(rf"^{re.escape(prefix)}(\d{{4}})$")
        max_year = -1
        max_value = None
        for key in item:
            m = year_pattern.match(key)
            if m:
                year = int(m.group(1))
                if year > max_year:
                    try:
                        val = int(item[key])
                        max_year = year
                        max_value = val
                    except (ValueError, TypeError):
                        pass
        return max_value
