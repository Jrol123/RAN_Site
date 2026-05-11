# import time

# import sys
# import threading
# from datetime import date
from django.apps import AppConfig
# from django.conf import settings
# from django.utils import timezone
import logging

logger = logging.getLogger(__name__)

SLEEP_TIME = 1800


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"
    verbose_name = "Внутренние таблицы"

    # _watcher_started = False

    # def ready(self):
    #     # Предотвращаем двойной запуск при авторелоадере Django
    #     if settings.DEBUG and hasattr(sys, "argv") and "runserver" in sys.argv:
    #         if not getattr(sys, "runserver_started", False):
    #             sys.runserver_started = True
    #         else:
    #             return

    #     # Немедленная проверка при старте (пропущенные даты)
    #     self._check_and_run_if_needed()

    #     # Запускаем фоновый наблюдатель (один раз за всё время жизни процесса)
    #     if not CoreConfig._watcher_started:
    #         self._start_watcher_thread()
    #         CoreConfig._watcher_started = True

    # # ------------------------------------------------------------------
    # # Логика проверки и запуска команды
    # # ------------------------------------------------------------------
    # def _is_scheduled_today(self):
    #     today = date.today()
    #     scheduled_dates = getattr(settings, "IMPORT_JOURNALS_DATES", [])
    #     return today.strftime("%d.%m") in scheduled_dates

    # def _was_already_executed_today(self):
    #     from .models import TaskExecution

    #     obj, _ = TaskExecution.objects.get_or_create(task_name="get_journals_whitelist")
    #     if obj.last_run and obj.last_run.date() >= date.today():
    #         return True
    #     return False

    # def _run_command_and_update(self):
    #     from django.core.management import call_command
    #     from .models import TaskExecution

    #     task_name = "get_journals_whitelist"

    #     try:
    #         call_command("get_journals_whitelist")
    #     except Exception:
    #         logger.exception("Ошибка при выполнении команды импорта журналов")
    #     else:
    #         TaskExecution.objects.filter(task_name=task_name).update(
    #             last_run=timezone.now()
    #         )
    #         logger.info("Команда импорта журналов успешно выполнена")

    # def _check_and_run_if_needed(self):
    #     """Выполняет команду, если сегодня плановая дата и она ещё не выполнена."""
    #     if not self._is_scheduled_today():
    #         return
    #     if self._was_already_executed_today():
    #         return
    #     self._run_command_and_update()

    # # ------------------------------------------------------------------
    # # Фоновый наблюдатель (периодическая проверка во время работы)
    # # ------------------------------------------------------------------
    # def _start_watcher_thread(self):
    #     def watcher():
    #         # Первый запуск можно отложить, чтобы не мешать старту
    #         time.sleep(60)  # ждём минуту после старта
    #         while True:
    #             try:
    #                 self._check_and_run_if_needed()
    #             except Exception:
    #                 logger.exception("Ошибка в фоновом наблюдателе")
    #             # Проверяем каждые 30 минут (можно подобрать интервал)
    #             time.sleep(SLEEP_TIME)  # 1800 секунд = 30 минут

    #     thread = threading.Thread(
    #         target=watcher, daemon=True, name="journal-import-watcher"
    #     )
    #     thread.start()
