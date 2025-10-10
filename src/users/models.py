from django.contrib.auth.models import AbstractUser, Group
from django.db import models

from core.models import Department


class CustomUser(AbstractUser):
    # Добавляем дополнительные поля
    department = models.ForeignKey(
        Department,
        to_field="name",
        on_delete=models.CASCADE,
        related_name="user",
        verbose_name="Департамент",
        null=True,
        blank=True,
    )

    # Можно добавить другие поля:
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    birth_date = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self):
        return f"{self.username} ({self.department})"
