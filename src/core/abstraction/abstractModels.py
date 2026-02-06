from typing import TYPE_CHECKING
from django.conf import settings
from django.db.models import Model, ForeignKey, SET_NULL
from django.contrib.admin.decorators import display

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


class DateMixin(Model):
    """Миксин для корректного отображения дат в формате `view`"""
    
    @property
    @display(description="Даты")# Todo: Нужно научиться динамически менять название в зависимости от поля #51
    def formatted_dates(self):
        if self.dates and self.dates.lower and self.dates.upper: # type: ignore
            start = self.dates.lower.strftime("%d.%m.%Y") # type: ignore
            end = self.dates.upper.strftime("%d.%m.%Y") # type: ignore
            if start == end:
                return start
            return f"{start} — {end}"
        elif self.single_date: # type: ignore
            return self.single_date.strftime("%d.%m.%Y") # type: ignore
        return "Не указано"

    class Meta:
        abstract = True
