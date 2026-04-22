from datetime import date
from typing import Any

from django.contrib.admin.decorators import display
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.db.models import (
    AutoField,
    BooleanField,
    CharField,
    DateField,
    FloatField,
    ForeignKey,
    Model,
    PositiveIntegerField,
)

from core.abstraction.abstractModels import CreatedByMixin, EditedByMixin
from core.fields import Uint2Field
from core.models import Department

from .services import StatisticsService

User = get_user_model()


class BaseReport(CreatedByMixin, Model):
    """Базовая модель для всех отчетов"""

    JSON_FIELDS = ["Актуальность", "Новизна"]

    id: AutoField = AutoField(primary_key=True)
    department: ForeignKey = ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Отдел",
    )
    year_report: Uint2Field = Uint2Field(verbose_name="Год")
    start_date: DateField = DateField(verbose_name="Начальная дата")
    end_date: DateField = DateField(verbose_name="Конечная дата")

    @property
    def dates(self) -> tuple[date, date]:
        return (self.start_date, self.end_date)

    @property
    def statistics(self):
        """
        Статистика
        """
        pass

    def save(self, *args, **kwargs):
        if not self.department:
            # Автоматически заполняем департамент. Заполнение лишь первичное.
            self.department = self.created_by.department  # type: ignore
        self.year_report = self.start_date.year
        super().save(*args, **kwargs)

    class Meta:
        abstract = True


class IndividualReport(EditedByMixin, BaseReport):
    """Индивидуальный отчет ученого"""

    USER_STATUS_TYPES = {"draft": "Черновик", "in_progress": "Отправлен на проверку"}

    FULL_STATUS_TYPES = USER_STATUS_TYPES | {
        "declined": "Отклонен",
        "accepted": "Принят",
    }

    STATUS_CHOICES = list(FULL_STATUS_TYPES.items())

    status: CharField = CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="draft",
        verbose_name="Статус",
    )  # Можно временно сделать так, чтобы пользователь менял ручками

    class Meta:
        verbose_name = "Индивидуальный отчет"
        verbose_name_plural = "Индивидуальные отчеты"
        unique_together = ("created_by", "start_date", "end_date")
        # ordering = ["-period__start_date", "user__last_name"]

    @property
    def statistics(self) -> list[Model]:
        return StatisticsService.get_filtered_objects(self.dates, self.created_by)

    def __str__(self) -> str:
        return f"Отчет {self.created_by.full_name} за  {self.dates[0].year}"


class ReportItem(Model):
    report: ForeignKey = ForeignKey(
        IndividualReport,
        on_delete=models.CASCADE,
        related_name="r_items",
    )
    content_type: ForeignKey = ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id: PositiveIntegerField = PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    is_selected_user: BooleanField = BooleanField(
        default=None, blank=True
    )  # Выбрана в пользовательском отчете
    is_selected_department: BooleanField = BooleanField(
        default=False
    )  # Выбрана в департаментском отчете

    comment_fields = models.JSONField(
        blank=True, null=True
    )  # Если null, то человек не выбрал работу

    class Meta:
        unique_together = ("report", "content_type", "object_id")

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)


class DepartmentReport(BaseReport):
    """Отчет подразделения"""

    STATUS_TYPES = {"draft": "Черновик", "done": "Закончен"}
    STATUS_CHOICES = list(STATUS_TYPES.items())

    status: CharField = CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="draft",
        verbose_name="Статус",
    )

    class Meta:
        verbose_name = "Отчет подразделения"
        verbose_name_plural = "Отчеты подразделений"
        unique_together = ("department", "start_date", "end_date")
        # unique_together = ["department", "period"]
        # ordering = ["-period__start_date", "department__name"]

    def __str__(self):
        return f"Отчет по {self.department} за {self.dates[0].year}"

    @property
    def statistics(self):
        return StatisticsService.get_filtered_objects(
            self.dates, department=self.department
        )

    def get_individual_reports_status(self):
        """Статус индивидуальных отчетов сотрудников"""
        department_users = User.objects.filter(department=self.department)
        individual_reports = IndividualReport.statistics.filter(
            user__in=department_users, dates=self.dates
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


class CPPSReport(EditedByMixin, BaseReport):
    """КБПР"""

    # USER_STATUS_TYPES = {"draft": "Черновик", "in_progress": "Отправлен на проверку"}

    # FULL_STATUS_TYPES = USER_STATUS_TYPES | {
    #     "declined": "Отклонен",
    #     "accepted": "Принят",
    # }

    # STATUS_CHOICES = list(FULL_STATUS_TYPES.items())

    # status: CharField = CharField(
    #     max_length=20,
    #     choices=STATUS_CHOICES,
    #     default="draft",
    #     verbose_name="Статус",
    # )
    class Meta:
        verbose_name = "КБПР"
        verbose_name_plural = "КБПР"


CPPSReport._meta.get_field("created_by").verbose_name = "Пользователь"
CPPSReport._meta.get_field("created_by").help_text = None


class CPPSArbitrary(Model):
    cpps: ForeignKey = ForeignKey(
        CPPSReport,
        models.PROTECT,
    )
    name: CharField = CharField(max_length=100, verbose_name="Название критерия")
    value: FloatField = FloatField(verbose_name="Баллы")

    class Meta:
        verbose_name = "Дополнительные баллы"
        verbose_name_plural = verbose_name
