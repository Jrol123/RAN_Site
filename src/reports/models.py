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
from core.abstraction.abstractModels import PeriodMixin
from core.fields import Uint1Field, Uint2Field
from core.models import Author, Department
from publications.models import Publication

User = get_user_model()


class Statistic(Model):
    id: AutoField = AutoField(primary_key=True)
    work_name: CharField = CharField(verbose_name="Название работы")
    class Meta:
        managed = False
        verbose_name = "Статистика"
        verbose_name_plural = verbose_name
        db_table = 'statistic'
        


class BaseReport(PeriodMixin, Model):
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
    def statistics(self):
        """
        Статистика
        """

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

    def __str__(self):
        return f"Отчет {self.user.full_name} {self.period}"

    def save(self, *args, **kwargs):
        if not self.department:
            # Автоматически заполняем департамент. Заполнение лишь первичное.
            self.department = self.user.department
        super().save(*args, **kwargs)
        
    @property
    def statistics(self):
        pass

    # def calculate_statistics(self, force_update=False):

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
        individual_reports = IndividualReport.objects.filter(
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

    def get_statistics(self):
        return self.calculate_statistics()

    def get_individual_reports_status(self):
        """Статус индивидуальных отчетов сотрудников"""
        department_users = User.objects.filter(department=self.department)
        individual_reports = IndividualReport.objects.filter(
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
