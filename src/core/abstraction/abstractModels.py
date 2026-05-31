from datetime import date, timedelta
from typing import TYPE_CHECKING

from django.conf import settings
from django.contrib.admin.decorators import display
from django.contrib.contenttypes.fields import GenericRelation
from django.db.models import SET_NULL, DateField, FloatField, ForeignKey, Model
from django.utils import timezone

if TYPE_CHECKING:
    pass

ONE_DAY = timedelta(days=1)

BAD_DATE = date(1, 1, 1)


def current_date() -> date:
    return timezone.now().date()


def current_year() -> int:
    return current_date().year


def date_for_year(year: int = current_year()) -> date:
    return date(year, 1, 1)


def dates_for_year(year: int = current_year()) -> tuple[date, date]:
    return date_for_year(year), date_for_year(year + 1) - ONE_DAY


def date_for_quartile(year: int, quartile: int) -> date:
    # quartile = 5 — переход на следующий год
    quartile -= 1
    if quartile not in range(0, 4 + 1):
        raise ValueError("Квартиль должен быть от 1 до 4")

    return date(year + quartile // 4, 1 + 3 * (quartile % 4), 1)


def dates_for_quartile(year: int, quartile: int) -> tuple[date, date]:
    return (
        date_for_quartile(year, quartile),
        date_for_quartile(year, quartile + 1) - ONE_DAY,
    )


class GenericReportItemMixin(Model):
    """Mixin для `GenericKey` для `ReportItem`"""

    report = GenericRelation("reports.ReportItem")

    class Meta:
        abstract = True


class CreatedByMixin(Model):
    """Миксин для добавления поля `created_by`"""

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


class AffiliationModelMixin(Model):
    """Миксин для добавления и высчитывания поля `total_affiliation`"""

    total_affiliation: FloatField = FloatField(
        verbose_name="Общая аффиляция",
        default=0,
        # editable=False
    )

    class Meta:
        abstract = True


class EditedByMixin(Model):
    """Мискин для добавления поля `edited_by`"""

    edited_by: ForeignKey = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=SET_NULL,
        null=True,
        blank=True,
        editable=False,  # поле не редактируется вручную
        related_name="%(class)s_editor",
        verbose_name="Последний изменивший запись",
    )

    class Meta:
        abstract = True


class DateMixin(Model):
    """Миксин для корректного отображения дат в формате `view`

    Модель должна иметь dates *Не задаю его здесь чтобы можно было указать `verbose_name`*
    """

    single_date: DateField = DateField(blank=True, null=True)

    @property
    @display(
        description="Даты"
    )  # Todo: Нужно научиться динамически менять название в зависимости от поля #51
    def formatted_dates(self):
        if self.dates and self.dates.lower and self.dates.upper:  # type: ignore
            start = self.dates.lower.strftime("%d.%m.%Y")  # type: ignore
            end = self.dates.upper.strftime("%d.%m.%Y")  # type: ignore
            if start == end:
                return start
            return f"{start} — {end}"
        elif self.single_date:  # type: ignore
            return self.single_date.strftime("%d.%m.%Y")  # type: ignore
        return "Не указано"

    def save(self, *args, **kwargs):
        if self.dates and self.dates.lower and self.dates.upper:  # type: ignore
            if self.dates.lower == self.dates.upper:  # type: ignore
                self.single_date = self.dates.lower  # type: ignore
                # self.dates = DateRange(self.dates.lower, self.dates.upper, bounds='[]')

        super().save(*args, **kwargs)

    class Meta:
        abstract = True


class PeriodMixin(Model):
    """Миксин для работы с периодами"""

    start_date: DateField = DateField()
    end_date: DateField = DateField()

    class Meta:
        abstract = True

    @property
    def is_one_year(self) -> bool:
        return (
            self.start_date.year == self.end_date.year
            and (self.start_date.month == 1 and self.end_date.month == 12)
            and (self.start_date.day == 1 and self.end_date.day == 31)
        )

    @property
    def is_quartile(self) -> bool:
        return (
            self.start_date.year == self.end_date.year
            and (self.start_date.month == self.end_date.month - 3)
            and (self.start_date.day == self.end_date.day)
        )

    @property
    def period(self) -> str:
        """
        Период

        Returns:
            str: Период строчкой
        """
        if self.is_quartile:
            return f"за {self.start_date.month // 3  + 1} квартал {self.start_date.year} года"
        if self.is_one_year:
            return f"за {self.start_date.year} год"
        return f"с {self.start_date} по {self.start_date}"
