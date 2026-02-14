from datetime import datetime, timedelta
from typing import Optional
from django.db import models
from django.db.models import (
    Model,
    CharField,
    DateField,
    BooleanField,
    ForeignKey,
    AutoField,
    TextField,
)
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from core.abstraction.abstractModels import CreatedByMixin, PeriodMixin
from core.fields import Uint1Field, Uint2Field
from core.models import Author, Department
from publications.models import Publication
from .services import StatisticsService
from django.utils import timezone

User = get_user_model()


class Statistic(Model):
    id: AutoField = AutoField(primary_key=True)
    work_name: CharField = CharField(verbose_name="Название работы")

    class Meta:
        managed = False
        verbose_name = "Статистика"
        verbose_name_plural = verbose_name
        db_table = "statistic"


class BaseReport(PeriodMixin, CreatedByMixin, Model):
    """Базовая модель для всех отчетов"""

    STATUS_CHOICES = [
        ("draft", "Черновик"),
        ("submitted", "Отправлен"),
        # ("reviewed", "Рассмотрен"),
        ("approved", "Утвержден"),
        ("rejected", "Отклонен"),
    ]

    id: AutoField = AutoField(primary_key=True)
    start_year: Uint2Field = Uint2Field(
        verbose_name="Год начала отчета"
    )  # Основной год
    end_year: Uint2Field = Uint2Field(
        verbose_name="Год конца отчета"
    )  # Равняется конечному году
    quartile: Uint1Field = Uint1Field(verbose_name="Квартал", null=True, blank=True)

    status: CharField = CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="draft",
        verbose_name="Статус отправки",
    )

    @property
    def dates(self) -> tuple[datetime, datetime]:
        if self.quartile:
            return (
                datetime(
                    self.start_year,
                    1 + 3 * (self.quartile - 1),
                    1,
                    tzinfo=timezone.get_current_timezone(),
                ),
                datetime(
                    self.start_year,
                    1 + 3 * (self.quartile),
                    1,
                    tzinfo=timezone.get_current_timezone(),
                )
                - timedelta(days=1),
            )
        return (
            datetime(self.start_year, 1, 1, tzinfo=timezone.get_current_timezone()),
            datetime(self.start_year + 1, 1, 1, tzinfo=timezone.get_current_timezone()),
        )

    @property
    def statistics(self):
        """
        Статистика
        """
        pass
        

    class Meta:
        abstract = True


class IndividualReport(BaseReport):
    """Индивидуальный отчет ученого"""

    user: ForeignKey = ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="individual_reports",
        verbose_name="Ученый",
        null=True,
    )
    department: ForeignKey = ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Департамент",
        help_text="Департамент, в котором был пользователь на момент создания отчёта",
    )

    class Meta:
        verbose_name = "Индивидуальный отчет"
        verbose_name_plural = "Индивидуальные отчеты"
        # ordering = ["-period__start_date", "user__last_name"]
        
    @property
    def statistics(self):
        return StatisticsService.get_statistics(self.dates, self.user)

    def __str__(self):
        return f"Отчет {self.user.full_name} {self.period}"

    def save(self, *args, **kwargs) -> None:
        if not self.department:
            # Автоматически заполняем департамент. Заполнение лишь первичное.
            self.department = self.user.department
        super().save(*args, **kwargs)

    # def calculate_statistics(self, force_update=False):
    #     """Вычисление статистики по работам ученого за период"""
    #     from django.db.models import Count, Sum, Q
    #     from django.utils import timezone

    #     # Если статистика актуальна и не требуется принудительное обновление
    #     if (
    #         self.statistics_updated_at
    #         and (timezone.now() - self.statistics_updated_at).days < 1
    #         and not force_update
    #     ):
    #         return self.statistics_cache

    #     # Получаем все работы пользователя за период отчета
    #     content_type = ContentType.objects.get_for_model(Publication)
    #     user_authors = Author.objects.filter(
    #         content_type=content_type,
    #         object_id__in=Publication.objects.filter(
    #             created_by=self.user,
    #             created_at__range=[
    #                 self.str_period.start_date,
    #                 self.str_period.end_date,
    #             ],
    #         ).values_list("id", flat=True),
    #         employee=self.user,
    #     )

    #     # Статистика по типам публикаций
    #     statistics = {
    #         "publications": {
    #             "total": Publication.objects.filter(
    #                 created_by=self.user,
    #                 created_at__range=[
    #                     self.str_period.start_date,
    #                     self.str_period.end_date,
    #                 ],
    #             ).count(),
    #             "by_type": Publication.objects.filter(
    #                 created_by=self.user,
    #                 created_at__range=[
    #                     self.str_period.start_date,
    #                     self.str_period.end_date,
    #                 ],
    #             )
    #             .values("publication_type")
    #             .annotate(count=Count("id")),
    #         },
    #         "conference_presentations": ConferencePresentation.objects.filter(
    #             created_by=self.user,
    #             created_at__range=[
    #                 self.str_period.start_date,
    #                 self.str_period.end_date,
    #             ],
    #         ).count(),
    #         "coauthors": {
    #             "total": user_authors.values("employee").distinct().count(),
    #             "internal": user_authors.filter(employee__department=self.department)
    #             .values("employee")
    #             .distinct()
    #             .count(),
    #             "external": user_authors.exclude(employee__department=self.department)
    #             .values("employee")
    #             .distinct()
    #             .count(),
    #         },
    #         "total_affiliation": user_authors.aggregate(total=Sum("int_affiliation"))[
    #             "total"
    #         ]
    #         or 0,
    #     }

    #     # Сохраняем в кэш
    #     self.statistics_cache = statistics
    #     self.statistics_updated_at = timezone.now()
    #     self.save(update_fields=["statistics_cache", "statistics_updated_at"])

    #     return statistics

    # def get_statistics(self):
    #     """Получение статистики (с вычислением при необходимости)"""
    #     return self.calculate_statistics()


class DepartmentReport(BaseReport):
    """Отчет подразделения"""

    department: ForeignKey = ForeignKey(
        "core.Department",
        on_delete=models.CASCADE,
        related_name="department_reports",
        verbose_name="Подразделение",
    )
    created_by: ForeignKey = ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="created_department_reports",
        verbose_name="Создатель отчета",
    )

    # Кэш статистики
    statistics_cache = models.JSONField(
        default=dict, blank=True, verbose_name="Кэш статистики"
    )

    class Meta:
        verbose_name = "Отчет подразделения"
        verbose_name_plural = "Отчеты подразделений"
        # unique_together = ["department", "period"]
        # ordering = ["-period__start_date", "department__name"]

    def __str__(self):
        return f"Отчет {self.department} за {self.period}"

    def calculate_statistics(self):
        """Вычисление статистики по подразделению"""
        # Получаем всех пользователей подразделения
        department_users = User.objects.filter(department=self.department)

        # Получаем индивидуальные отчеты сотрудников за этот период
        individual_reports = IndividualReport.statistics.filter(
            user__in=department_users, period=self.period
        )

        # Агрегируем статистику
        total_publications = sum(
            report.statistics_cache.get("publications", {}).get("total", 0)
            for report in individual_reports
        )

        total_presentations = sum(
            report.statistics_cache.get("conference_presentations", 0)
            for report in individual_reports
        )

        # Собираем статистику
        statistics = {
            "total_users": department_users.count(),
            "submitted_reports": individual_reports.filter(status="submitted").count(),
            "pending_reports": department_users.count()
            - individual_reports.filter(status="submitted").count(),
            "total_publications": total_publications,
            "total_presentations": total_presentations,
            "users_without_reports": list(
                department_users.exclude(
                    id__in=individual_reports.values_list("user_id", flat=True)
                ).values("id", "username", "first_name", "last_name")
            ),
        }

        self.statistics_cache = statistics
        self.save(update_fields=["statistics_cache"])

        return statistics

    @property
    def statistics(self):
        return StatisticsService.get_statistics(self.dates, department=self.department)
    
    def get_statistics(self):
        return self.calculate_statistics()

    def get_individual_reports_status(self):
        """Статус индивидуальных отчетов сотрудников"""
        department_users = User.objects.filter(department=self.department)
        individual_reports = IndividualReport.statistics.filter(
            user__in=department_users, period=self.period
        )

        status = []
        for user in department_users:
            report = individual_reports.filter(user=user).first()
            status.append(
                {
                    "user": user,
                    "has_report": report is not None,
                    "report_status": report.status if report else None,
                }
            )

        return status


# class KeyResultCategory(models.Model):
#     """Категория ключевых результатов"""

#     name: CharField = CharField(max_length=200, verbose_name="Название категории")
#     description = models.TextField(blank=True, verbose_name="Описание")
#     order = models.IntegerField(default=0, verbose_name="Порядок")

#     class Meta:
#         verbose_name = "Категория ключевых результатов"
#         verbose_name_plural = "Категории ключевых результатов"
#         ordering = ["order", "name"]

#     def __str__(self):
#         return self.name


# class KeyResult(models.Model):
#     """Ключевой результат работы"""

#     # Ссылка на отчет (индивидуальный или отдела)
#     content_type: ForeignKey = ForeignKey(ContentType, on_delete=models.CASCADE)
#     object_id = models.PositiveIntegerField()
#     report = GenericForeignKey("content_type", "object_id")

#     # Категория результата
#     category: ForeignKey = ForeignKey(
#         KeyResultCategory,
#         on_delete=models.SET_NULL,
#         null=True,
#         blank=True,
#         verbose_name="Категория",
#     )

#     # Ссылка на работу (публикация, выступление и т.д.)
#     work_content_type: ForeignKey = ForeignKey(
#         ContentType, on_delete=models.CASCADE, related_name="key_results_work"
#     )
#     work_object_id = models.PositiveIntegerField()
#     work = GenericForeignKey("work_content_type", "work_object_id")

#     # Описание результата
#     title: CharField = CharField(max_length=500, verbose_name="Заголовок")
#     description = models.TextField(verbose_name="Описание")
#     description_source: CharField = CharField(
#         max_length=50,
#         choices=[
#             ("manual", "Ручное заполнение"),
#             ("ai", "ИИ-генерация"),
#             ("imported", "Импортировано"),
#         ],
#         default="manual",
#         verbose_name="Источник описания",
#     )

#     # Мета-информация
#     created_by: ForeignKey = ForeignKey(
#         User, on_delete=models.CASCADE, verbose_name="Создатель"
#     )
#     created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
#     updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
#     is_approved = BooleanField(default=False, verbose_name="Утвержден")
#     approved_by: ForeignKey = ForeignKey(
#         User,
#         on_delete=models.SET_NULL,
#         null=True,
#         blank=True,
#         related_name="approved_key_results",
#         verbose_name="Утвердил",
#     )
#     approved_at = models.DateTimeField(
#         null=True, blank=True, verbose_name="Дата утверждения"
#     )

#     class Meta:
#         verbose_name = "Ключевой результат"
#         verbose_name_plural = "Ключевые результаты"
#         ordering = ["-created_at"]

#     def __str__(self):
#         return f"{self.title} ({self.get_report_type_display()})"

#     @property
#     def report_type(self):
#         """Тип отчета (индивидуальный или отдел)"""
#         if self.content_type.model == "individualreport":
#             return "individual"
#         elif self.content_type.model == "departmentreport":
#             return "department"
#         return "unknown"

#     def get_report_type_display(self):
#         types = {
#             "individual": "Индивидуальный",
#             "department": "Отдел",
#             "unknown": "Неизвестно",
#         }
#         return types.get(self.report_type, "Неизвестно")


# class KeyResultTemplate(models.Model):
#     """Шаблон для описания ключевых результатов"""

#     TEMPLATE_TYPE_CHOICES = [
#         ("article", "Статья"),
#         ("monograph", "Монография"),
#         ("conference", "Выступление на конференции"),
#         ("patent", "Патент"),
#         ("project", "Проект"),
#     ]

#     name: CharField = CharField(max_length=200, verbose_name="Название шаблона")
#     template_type: CharField = CharField(
#         max_length=50, choices=TEMPLATE_TYPE_CHOICES, verbose_name="Тип шаблона"
#     )
#     content = models.TextField(verbose_name="Содержание шаблона")
#     variables = models.JSONField(
#         default=list,
#         blank=True,
#         verbose_name="Переменные",
#         help_text="Список переменных, которые можно использовать в шаблоне",
#     )
#     is_active = BooleanField(default=True, verbose_name="Активен")

#     class Meta:
#         verbose_name = "Шаблон ключевого результата"
#         verbose_name_plural = "Шаблоны ключевых результатов"

#     def __str__(self):
#         return f"{self.name} ({self.get_template_type_display()})"


# class AIProcessingRequest(models.Model):
#     """Запрос на обработку ИИ"""

#     STATUS_CHOICES = [
#         ("pending", "Ожидает"),
#         ("processing", "В обработке"),
#         ("completed", "Завершено"),
#         ("failed", "Ошибка"),
#     ]

#     key_result: ForeignKey = ForeignKey(
#         KeyResult,
#         on_delete=models.CASCADE,
#         related_name="ai_requests",
#         verbose_name="Ключевой результат",
#     )
#     uploaded_file = models.FileField(
#         upload_to="ai_processing/%Y/%m/%d/", verbose_name="Загруженный файл"
#     )
#     status: CharField = CharField(
#         max_length=20, choices=STATUS_CHOICES, default="pending", verbose_name="Статус"
#     )
#     ai_service: CharField = CharField(
#         max_length=100,
#         default="openai",
#         verbose_name="Сервис ИИ",
#         help_text="Используемый сервис ИИ (OpenAI, YandexGPT и т.д.)",
#     )
#     request_data = models.JSONField(
#         default=dict, blank=True, verbose_name="Данные запроса"
#     )
#     response_data = models.JSONField(
#         default=dict, blank=True, verbose_name="Данные ответа"
#     )
#     generated_description = models.TextField(
#         blank=True, verbose_name="Сгенерированное описание"
#     )
#     error_message = models.TextField(blank=True, verbose_name="Сообщение об ошибке")

#     # Тайминги
#     created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
#     started_at = models.DateTimeField(
#         null=True, blank=True, verbose_name="Дата начала обработки"
#     )
#     completed_at = models.DateTimeField(
#         null=True, blank=True, verbose_name="Дата завершения"
#     )

#     class Meta:
#         verbose_name = "Запрос на обработку ИИ"
#         verbose_name_plural = "Запросы на обработку ИИ"
#         ordering = ["-created_at"]

#     def __str__(self):
#         return f"AI запрос для {self.key_result.title} ({self.status})"


# class ReportSubmissionTracking(models.Model):
#     """Отслеживание отправки отчетов"""

#     department: ForeignKey = ForeignKey(
#         "core.Department", on_delete=models.CASCADE, verbose_name="Подразделение"
#     )
#     period: ForeignKey = ForeignKey(
#         ReportPeriod, on_delete=models.CASCADE, verbose_name="Период"
#     )
#     user: ForeignKey = ForeignKey(
#         User, on_delete=models.CASCADE, verbose_name="Пользователь"
#     )
#     individual_report: ForeignKey = ForeignKey(
#         IndividualReport,
#         on_delete=models.SET_NULL,
#         null=True,
#         blank=True,
#         verbose_name="Индивидуальный отчет",
#     )
#     has_submitted = BooleanField(default=False, verbose_name="Отчет отправлен")
#     submitted_at = models.DateTimeField(
#         null=True, blank=True, verbose_name="Дата отправки"
#     )
#     reminder_sent_at = models.DateTimeField(
#         null=True, blank=True, verbose_name="Дата отправки напоминания"
#     )
#     reminders_count = models.IntegerField(
#         default=0, verbose_name="Количество напоминаний"
#     )

#     class Meta:
#         verbose_name = "Отслеживание отправки отчетов"
#         verbose_name_plural = "Отслеживание отправки отчетов"
#         unique_together = ["department", "period", "user"]

#     def __str__(self):
#         status = "отправлен" if self.has_submitted else "не отправлен"
#         return f"{self.user} - {self.period.name} ({status})"
