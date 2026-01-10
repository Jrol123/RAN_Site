from typing import TYPE_CHECKING
from django.conf import settings
from django.db.models import Model, ForeignKey, SET_NULL

if TYPE_CHECKING:
    pass


class CreatedByMixin(Model):
    """Миксин для добавления поля created_by."""

    created_by: ForeignKey = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=SET_NULL,
        null=True,
        verbose_name="Создатель",
        related_name="%(class)s_creator",
        help_text="Пользователь, создавший запись",
    )

    class Meta:
        abstract = True

    # def save(self, *args, **kwargs):
    #     """Автоматически заполняем created_by при создании."""

    #     super().save(*args, **kwargs)
