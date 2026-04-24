from django.utils.translation import gettext_lazy as _

from django.contrib.admin.decorators import display
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import CharField, ForeignKey

from core.models import Department


class ScientistRank(models.TextChoices):
    """Ранг учёного"""

    PRINCIPAL = "P", _("Главный")
    LEADING = "L", _("Ведущий")
    SENIOR = "S", _("Старший")
    REGULAR = "R", _("Обычный")  # ! Поправить?
    JUNIOR = "J", _("Младший")

    ADMIN = "ADMIN"  # утилитарное


class CustomUser(AbstractUser):
    # Добавляем дополнительные поля
    department: ForeignKey = ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="user",
        verbose_name="Подразделение",
    )

    rank: CharField = CharField(
        choices=ScientistRank,
        default=ScientistRank.REGULAR,
        # on_delete=models.PROTECT,
        # related_name="user",
        verbose_name="Ранг",
    )

    patronymic: CharField = CharField(
        "Отчество",
        max_length=255,
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    @property
    @display(description="Группы")
    def groups_str(self) -> str:
        return f"{', '.join(map(str, self.groups.all()))}"

    @property
    @display(description="ФИО")
    def full_name(self) -> str:
        """
        ФИО пользователя

        Returns:
            str: ФИО строкой
        """
        return f"{self.last_name} {self.first_name} {self.patronymic}"

    def __str__(self):
        return f"{self.full_name} ({self.department})"
