from django.contrib.admin.decorators import display
from django.core.exceptions import ValidationError
from django.contrib.contenttypes.fields import GenericRelation
from django.db.models import (
    CASCADE,
    AutoField,
    BooleanField,
    CharField,
    CheckConstraint,
    ForeignKey,
    Model,
    Q,
)

from core.abstraction.abstractModels import CreatedByMixin
from core.models import Author
from core.fields import Uint1Field, Uint2Field


class TeachingActivities(CreatedByMixin,Model):
    AUDITORY_CHOICES = [
        ("Студенты", "Студенты"),
        ("Аспиранты", "Аспиранты"),
    ]

    ACTIVITY_TYPE_CHOICES = [
        ("Учебная", "Учебная"),
        ("Научно-просветительская", "Научно-просветительская"),
    ]

    id: AutoField = AutoField(primary_key=True)
    author = GenericRelation(Author)

    course_name: CharField = CharField(max_length=255, verbose_name="Название курса")

    count_hours = Uint2Field(verbose_name="Количество часов")

    auditory: CharField = CharField(
        max_length=255, choices=AUDITORY_CHOICES, verbose_name="Аудитория"
    )

    quartet: Uint1Field = Uint1Field(verbose_name="Квартал")

    activity_type: CharField = CharField(
        max_length=127, choices=ACTIVITY_TYPE_CHOICES, verbose_name="Тип деятельности"
    )

    is_inner: BooleanField = BooleanField(default=True, verbose_name="Внутренняя")

    organization: CharField = CharField(
        max_length=100, null=True, blank=True, verbose_name="Организация"
    )

    class Meta:
        db_table = "schema_public.teaching_activities"
        verbose_name = "Преподавательская деятельность"
        verbose_name_plural = "Преподавательская деятельность"

        constraints = [
            CheckConstraint(
                check=Q(auditory__in=["Студенты", "Аспиранты"]),
                name="auditory_check",
            ),
            CheckConstraint(
                check=Q(activity_type__in=["Учебная", "Научно-просветительская"]),
                name="activity_type_check",
            ),
            CheckConstraint(
                condition=Q(quartet__gte=1) & Q(quartet__lte=4), name="quartet_check"
            ),
        ]

    def __str__(self):
        return f"{self.course_name} - {self.auditory} ({self.activity_type})"

    def clean(self):
        """Дополнительная валидация данных"""
        super().clean()

        # Проверка, что если is_inner=True, то organization может быть пустым
        # Если is_inner=False, то organization должно быть заполнено
        if not self.is_inner and not self.organization:
            raise ValidationError(
                {
                    "organization": "Для внешней деятельности необходимо указать организацию."
                }
            )

    def save(self, *args, **kwargs):
        """Переопределение save для автоматической валидации"""
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    @display(description="Вид деятельности")
    def activity_type_display(self) -> str:
        """Отображение типа деятельности"""
        return dict(self.ACTIVITY_TYPE_CHOICES).get(
            self.activity_type, self.activity_type
        )

    @property
    @display(description="Аудитория")
    def auditory_display(self) -> str:
        """Отображение аудитории"""
        return dict(self.AUDITORY_CHOICES).get(self.auditory, self.auditory)
