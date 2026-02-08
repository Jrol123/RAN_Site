from django.contrib.admin.decorators import display
from django.contrib.auth.models import AbstractUser, Group
from django.db import models
from django.db.models import CharField, ForeignKey

from core.models import Department


class CustomUser(AbstractUser):
    # Добавляем дополнительные поля
    department: ForeignKey = ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name="user",
        verbose_name="Департамент",
    )

    patronymic: CharField = CharField(
        "Отчество",
        max_length=255,
        null=True,
        blank=True,
    )

    # Можно добавить другие поля:
    # phone_number = models.CharField(max_length=15, blank=True, null=True)
    # birth_date = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    @property
    @display(description="ФИО")
    def full_name(self) -> str:
        """
        ФИО пользователя

        Returns:
            str: ФИО строчкой
        """
        return f"{self.last_name} {self.first_name} {self.patronymic}"

    def __str__(self):
        return f"{self.full_name} ({self.department})"
