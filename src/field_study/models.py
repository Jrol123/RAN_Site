from datetime import timedelta
from django.contrib.postgres.fields import DateRangeField
from django.contrib.contenttypes.fields import GenericRelation
from django.db.models import (
    Model,
    CASCADE,
    CheckConstraint,
    Q,
    AutoField,
    CharField,
    OneToOneField,
    DateField,
)
from core.abstraction.abstractModels import BAD_DATE, CreatedByMixin, GenericReportItemMixin
from core.models import Grant, Author


class FieldStudy(GenericReportItemMixin,CreatedByMixin, Model):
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
        verbose_name = "полевое исследование"
        verbose_name_plural = "полевые исследования"
        constraints = [
            CheckConstraint(
                check=Q(
                    financing_type__in=[
                        "budget",
                        "grant",
                        "other",
                    ]
                ),
                name="cns_financing_type",
            )
        ]
