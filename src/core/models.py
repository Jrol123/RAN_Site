from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.contrib.postgres.fields import DateRangeField
from django.db import models
from django.db.models import AutoField, BooleanField, CharField, ForeignKey

from core.fields import Uint1Field, Uint2Field


class Department(models.Model):
    name: CharField = CharField(
        max_length=255,
        primary_key=True,
        verbose_name="Название",
    )

    class Meta:
        verbose_name = "Департамент"
        verbose_name_plural = "Департаменты"

    def __str__(self):
        return f"{self.name}"


class Author(models.Model):
    content_type: ForeignKey = ForeignKey(
        ContentType, on_delete=models.CASCADE, null=True, blank=True
    )
    object_id: models.PositiveIntegerField = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    employee: ForeignKey = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="author",
        verbose_name="Автор",
    )
    department_at_moment: ForeignKey = ForeignKey(
        Department,
        # to_field="name",
        on_delete=models.CASCADE,
        related_name="author",
        verbose_name="Департамент",
        help_text="Департамент, в котором автор был на момент работы",
    )
    int_affiliation: Uint1Field = Uint1Field(
        default=1, verbose_name="Количество аффиляций"
    )
    role: CharField = CharField(
        max_length=20, blank=True, null=True, verbose_name="Роль"
    )
    has_read: BooleanField = BooleanField(
        default=False,
        db_comment="Прочитал ли пользователь объект, в котором его указали",
    )  # 33

    class Meta:
        # db_table = "schema_public.authors"
        verbose_name = "Автор работы из Вашего института"
        verbose_name_plural = "Авторы работы из Вашего института"
        # constraints = [
        #     models.UniqueConstraint(
        #         fields=["id_object", "idx"], name="unique_author_role_per_object"
        #     )
        # ]

    # def save(self, *args, **kwargs):
    #     if not self.pk:  # Только для новых объектов, а не при обновлении
    #         max_idx = Author.objects.filter(id_object=self.id_object).aggregate(
    #             models.Max("idx")
    #         )["idx__max"]
    #         self.idx = (max_idx + 1) if max_idx is not None else 1
    #     super().save(*args, **kwargs)

    # def __str__(self):
    #     return f"Автор {self.id_object}"


class Grant(models.Model):
    ROLE_CHOICES = [
        ("Исполнитель", "Исполнитель"),
        ("Руководитель", "Руководитель"),
    ]

    id: AutoField = AutoField(primary_key=True)
    organization_exec: CharField = CharField(
        max_length=100, verbose_name="Организация-исполнитель"
    )
    organization_giver: CharField = CharField(
        max_length=100, verbose_name="Организация-грантодатель"
    )
    index_grant: Uint2Field = Uint2Field(verbose_name="Индекс гранта")
    grant_term: DateRangeField = DateRangeField(verbose_name="Сроки гранта")
    role: CharField = CharField(
        max_length=20, choices=ROLE_CHOICES, verbose_name="Роль"
    )
    url: models.URLField = models.URLField(max_length=255, blank=True, null=True)

    class Meta:
        # db_table = "schema_public.grants"
        verbose_name = "Грант"
        verbose_name_plural = "Гранты"
        constraints = [
            models.CheckConstraint(
                check=models.Q(role__in=["Исполнитель", "Руководитель"]),
                name="role_check",
            ),
        ]

    def __str__(self):
        return f"Грант {self.id}"


class JournalType(models.Model):
    id: AutoField = AutoField(primary_key=True)
    name: CharField = CharField(
        max_length=50, unique=True, verbose_name="Название типа"
    )
    # code: CharField = CharField(max_length=20, unique=True, verbose_name="Код")
    priority: Uint1Field = Uint1Field(
        default=10, verbose_name="Приоритет", help_text="меньше = важнее"
    )
    
    class Meta:
        ordering = ["priority"]

    def __str__(self):
        return self.name


class Quartile(models.Model):
    journal_type: ForeignKey = ForeignKey(
        JournalType, on_delete=models.CASCADE, related_name="quartiles"
    )
    name: CharField = CharField(max_length=10, verbose_name="Название квартиля")
    order: Uint1Field = Uint1Field(verbose_name="Порядковый номер")

    class Meta:
        unique_together = ("journal_type", "name")
        ordering = ["journal_type", "order"]

    def __str__(self) -> str:
        return f"{self.name}"


class Journal(models.Model):

    name: CharField = CharField(
        max_length=255, unique=True, verbose_name="Название журнала"
    )
    journal_type: ForeignKey = ForeignKey(
        JournalType, on_delete=models.PROTECT, verbose_name="Тип журнала"
    )
    quartile: ForeignKey = ForeignKey(
        Quartile,
        on_delete=models.PROTECT,
        null=True,
        verbose_name="Квартиль",
    )

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Журнал"
        verbose_name_plural = "Журналы"
