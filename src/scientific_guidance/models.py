from datetime import datetime
from typing import Literal

from django.contrib.admin.decorators import display
from django.contrib.contenttypes.fields import GenericRelation
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import AutoField, CharField, DateField
from django.utils import timezone

from core.abstraction.abstractModels import BAD_DATE, CreatedByMixin, current_year
from core.fields import Uint2Field
from core.models import Author


class ScientificGuidance(CreatedByMixin, models.Model):
    WORK_TYPE_CHOICES = [
        ("Кандидатская", "Кандидатская"),
        ("Докторская", "Докторская"),
    ]

    id: AutoField = AutoField(primary_key=True)
    author = GenericRelation(Author)

    work_type: CharField = CharField(
        max_length=100, choices=WORK_TYPE_CHOICES, verbose_name="Вид работы"
    )

    year = Uint2Field(verbose_name="Год", default=current_year)
    date: DateField = DateField(default=BAD_DATE)

    # Поля для информации о студенте/аспиранте
    first_name: CharField = CharField(max_length=100, verbose_name="Имя")
    second_name: CharField = CharField(max_length=100, verbose_name="Отчество")
    last_name: CharField = CharField(max_length=100, verbose_name="Фамилия")

    year_start: Uint2Field = Uint2Field(verbose_name="Год начала руководства")

    defence_date: DateField = DateField(
        null=True, blank=True, verbose_name="Дата защиты"
    )

    def save(self, *args, **kwargs) -> None:
        if self.year:
            self.date = datetime(
                self.year, 1 + 3 * 3, 1, tzinfo=timezone.get_current_timezone()
            )
        super().save(*args, **kwargs)

    class Meta:
        # Если используется схема public
        # db_table = "schema_public.scientific_guidance"

        verbose_name = "Научное руководство"
        verbose_name_plural = "Научные руководства"

        # Добавляем ограничение CHECK для work_type
        constraints = [
            models.CheckConstraint(
                check=models.Q(work_type__in=["Кандидатская", "Докторская"]),
                name="work_type_check",
            ),
        ]

    def __str__(self):
        return f"{self.last_name} {self.first_name} {self.second_name} - {self.work_type} ({self.year_start})"

    def clean(self):
        """Дополнительная валидация данных"""
        super().clean()

        # Проверка, что defence_date не раньше year_start
        if self.defence_date:
            if self.defence_date.year < self.year_start:
                raise ValidationError(
                    {
                        "defence_date": "Дата защиты не может быть раньше года начала руководства."
                    }
                )

    # def save(self, *args, **kwargs):
    #     """Переопределение save для автоматической валидации"""
    #     self.full_clean()  # Вызовет clean() и проверит ограничения
    #     super().save(*args, **kwargs)

    @property
    @display(description="Полное имя кандидата")
    def student_full_name(self) -> str:
        """Полное имя кандидата"""
        return f"{self.last_name} {self.first_name} {self.second_name}"

    @property
    @display(description="Статус работы")
    def status(self) -> Literal["Защищена"] | Literal["В процессе"]:
        """Статус работы"""
        if self.defence_date:
            return "Защищена"
        return "В процессе"
