from django.contrib.postgres.fields import DateRangeField
from django.db.models import (
    Model,
    CASCADE,
    CheckConstraint,
    Q,
    AutoField,
    CharField,
    OneToOneField,
)
from core.models import Grant


class FieldStudy(Model):
    FINANCING_TYPE_CHOICES = [
        ("budget", "Бюджет"),
        ("grant", "Грант"),
        ("other", "Иное"),
    ]

    id: AutoField = AutoField(primary_key=True)
    grant: OneToOneField = OneToOneField(
        Grant, verbose_name="Грант", on_delete=CASCADE, null=True, blank=True
    )
    goal: CharField = CharField(max_length=255, verbose_name="Цель")
    region: CharField = CharField(max_length=255, verbose_name="Регион")
    dates: DateRangeField = DateRangeField(verbose_name="Даты")
    financing_type: CharField = CharField(
        max_length=100, verbose_name="Вид финансирования"
    )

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
