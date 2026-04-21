from datetime import timedelta

from django.contrib.contenttypes.fields import GenericRelation
from django.contrib.postgres.fields import DateRangeField
from django.db.models import (
    CASCADE,
    AutoField,
    CharField,
    CheckConstraint,
    DateField,
    FloatField,
    Model,
    OneToOneField,
    PositiveIntegerField,
    Q,
)
from django_jsonform.models.fields import ArrayField

from core.abstraction.abstractModels import (
    BAD_DATE,
    CreatedByMixin,
    DateMixin,
    GenericReportItemMixin,
)
from core.models import Author, Grant


class FieldStudy(GenericReportItemMixin, CreatedByMixin, Model):
    FINANCING_TYPE_CHOICES = [
        ("budget", "Бюджет"),
        ("grant", "Грант"),
        ("other", "Иное"),
    ]

    id: AutoField = AutoField(primary_key=True)
    author = GenericRelation(Author)
    grant: OneToOneField = OneToOneField(
        Grant, verbose_name="Грант", on_delete=CASCADE, null=True, blank=True
    )
    goal: CharField = CharField(max_length=255, verbose_name="Цель")
    region: CharField = CharField(max_length=255, verbose_name="Регион")
    dates: DateRangeField = DateRangeField(verbose_name="Даты")
    single_date: DateField = DateField(null=True, blank=True)
    date: DateField = DateField(default=BAD_DATE)
    financing_type: CharField = CharField(
        max_length=100,
        choices=FINANCING_TYPE_CHOICES,
        verbose_name="Вид финансирования",
    )

    def save(self, *args, **kwargs):
        # Нормализуем даты перед сохранением
        if self.dates and self.dates.lower and self.dates.upper:
            # Если обе даты одинаковые, создаем корректный DateRange
            if self.dates.lower == self.dates.upper:
                # print("we got the same date!")
                self.single_date = self.dates.lower
                # Используем тот же день для обеих границ

        if self.single_date:
            self.date = self.single_date
        elif self.dates and self.dates.upper is not None:
            if self.dates.upper_inc:
                self.date = self.dates.upper
            else:
                self.date = self.dates.upper - timedelta(days=1)

        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Полевое исследование"
        verbose_name_plural = "Полевые исследования"
        constraints = [
            CheckConstraint(
                condition=Q(
                    financing_type__in=[
                        "budget",
                        "grant",
                        "other",
                    ]
                ),
                name="cns_financing_type",
            )
        ]


class FieldResearchReport(CreatedByMixin, GenericReportItemMixin, DateMixin, Model):
    # objects = AbstractManager()

    author = GenericRelation(Author)
    place: CharField = CharField(max_length=20, verbose_name="Место")
    dates = DateRangeField(verbose_name="Даты")
    place_with_report: CharField = CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name="Где хранится отчёт",
        help_text="URL / архив",
    )
    date: DateField = DateField(default=BAD_DATE)
    total_affiliation: FloatField = FloatField(
        verbose_name="Общая аффиляция",
        db_comment="ВЫСЧИТЫВАЕТСЯ АВТОМАТИЧЕСКИ",
        default=0,
        # editable=False
    )

    foreign_work: ArrayField = ArrayField(
        CharField(max_length=255),
        blank=True,
        null=True,
        verbose_name="Участники из других институтов",
        db_comment="Участники не из нашего института (с нулевой аффиляцией)",
    )
    count_foreign_work: PositiveIntegerField = PositiveIntegerField(
        default=0,
        verbose_name="Количество участников из других институтов",
        # editable=False,
        db_comment="ВЫСЧИТЫВАЕТСЯ АВТОМАТИЧЕСКИ",
    )

    def save(self, *args, **kwargs):
        if self.dates and self.dates.upper is not None:
            if self.dates.upper_inc:
                self.date = self.dates.upper
            else:
                self.date = self.dates.upper - timedelta(days=1)
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Отчёт о полевом исследовании"
        verbose_name_plural = "Отчёты о полевых исследованиях"
