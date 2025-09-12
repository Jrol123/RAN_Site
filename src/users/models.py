from django.contrib.auth.models import AbstractUser, Group
from django.db import models

class CustomUser(AbstractUser):
    # Добавляем дополнительные поля
    department = models.CharField(
        max_length=100, 
        verbose_name="Департамент",
        blank=True,  # Поле необязательное
        null=True    # Может быть пустым в БД
    )
    # Можно добавить другие поля:
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    birth_date = models.DateField(null=True, blank=True)
    
    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return f"{self.username} ({self.department})"