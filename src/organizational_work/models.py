from datetime import timedelta
from django.contrib.postgres.fields import DateRangeField
from django.contrib.contenttypes.fields import GenericRelation
from django.db import models

from core.abstraction.abstractModels import BAD_DATE, CreatedByMixin, DateMixin, GenericReportItemMixin
from core.fields import Uint2Field
from core.models import Author


class OrganizationalWork(GenericReportItemMixin,CreatedByMixin, DateMixin, models.Model):
    STATUS_CHOICES = [
        ("Международная", "Международная"),
        ("Всероссийская", "Всероссийская"),
        ("Региональная", "Региональная"),
    ]

    FORMAT_EVENT_CHOICES = [
        ("Очный", "Очный"),
        ("Онлайн", "Онлайн"),
        ("Смешанный", "Смешанный"),
    ]

    FORMAT_CATEGORY_CHOICES = [
        ("Научная", "Научная"),
        ("Учебная", "Учебная"),
        ("Научно-просветительская", "Научно-просветительская"),
    ]

    WORK_TYPE_CHOICES = [
        ("Конференция", "Конференция"),
        ("Семинар", "Семинар"),
        ("Лекция", "Лекция"),
        ("Лекторий", "Лекторий"),
        ("Выставка", "Выставка"),
        ("Курс лекций", "Курс лекций"),
        ("Цикл семинаров", "Цикл семинаров"),
    ]

    SCIENTIFIC_WORK_TYPE_CHOICES = [
        ("Конференция", "Конференция"),
        ("Семинар", "Семинар"),
    ]

    POP_SCIENTIFIC_WORK_TYPE_CHOICES = [
        ("Лекция", "Лекция"),
        ("Лекторий", "Лекторий"),
        ("Выставка", "Выставка"),
    ]

    EDUCATIONAL_WORK_TYPE_CHOICES = [
        ("Курс лекций", "Курс лекций"),
        ("Цикл семинаров", "Цикл семинаров"),
    ]

    id: models.AutoField = models.AutoField(primary_key=True)
    author = GenericRelation(Author)
    format_event: models.CharField = models.CharField(
        max_length=100, choices=FORMAT_EVENT_CHOICES, verbose_name="Формат проведения"
    )
    city: models.CharField = models.CharField(
        max_length=100, verbose_name="Город проведения"
    )
    dates: DateRangeField = DateRangeField(verbose_name="Даты проведения")
    single_date: models.DateField = models.DateField(null=True, blank=True)
    date: models.DateField = models.DateField(default=BAD_DATE)
    approx_count_participants = Uint2Field(
        blank=True, null=True, verbose_name="Приблизительное количество участников"
    )
    status: models.CharField = models.CharField(
        max_length=100, choices=STATUS_CHOICES, verbose_name="Статус"
    )
    category: models.CharField = models.CharField(
        max_length=100, choices=FORMAT_CATEGORY_CHOICES, verbose_name="Категория"
    )
    work_type: models.CharField = models.CharField(
        max_length=100, choices=WORK_TYPE_CHOICES, verbose_name="Вид работы"
    )

    def save(self, *args, **kwargs):
        # Нормализуем даты перед сохранением
        if self.dates and self.dates.lower and self.dates.upper:
            # Если обе даты одинаковые, создаем корректный DateRange
            if self.dates.lower == self.dates.upper:
                self.single_date = self.dates.lower
                # Используем тот же день для обеих границ
                # self.dates = DateRange(self.dates.lower, self.dates.upper, bounds='[]')

        if self.single_date:
            self.date = self.single_date
        elif self.dates and self.dates.upper is not None:
            if self.dates.upper_inc:
                self.date = self.dates.upper
            else:
                self.date = self.dates.upper - timedelta(days=1)

        super().save(*args, **kwargs)
        
    def __str__(self) -> str:
        return "Организационная работа " + str(self.id)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(format_event__in=["Очный", "Онлайн", "Смешанный"]),
                name="cns_format_event",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status__in=["Международная", "Всероссийская", "Региональная"]
                ),
                name="cns_status",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    category__in=["Научная", "Учебная", "Научно-просветительская"]
                ),
                name="cns_category",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(category="Научная")
                    | models.Q(work_type__in=["Конференция", "Семинар"])
                ),
                name="cns_work_type_scientific",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(category="Учебная")
                    | models.Q(work_type__in=["Курс лекций", "Цикл семинаров"])
                ),
                name="cns_work_type_educational",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(category="Научно-просветительская")
                    | models.Q(work_type__in=["Лекция", "Лекторий", "Выставка"])
                ),
                name="cns_work_type_sciedu",
            ),
        ]
        verbose_name = "Организационная работа"
        verbose_name_plural = "Организационные работы"
