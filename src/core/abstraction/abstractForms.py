from django.contrib.admin.widgets import AdminDateWidget
from django.contrib.postgres.forms import RangeWidget
from django.forms import ModelForm, MultiWidget, TextInput, DateInput
from psycopg2.extras import DateRange


class ReadonlyDateRangeWidget(MultiWidget):
    def __init__(self, attrs=None):
        print("I am alive!")
        widgets = [
            TextInput(attrs={"readonly": True, "style": "width: 100px;"}),
            TextInput(
                attrs={"readonly": True, "style": "width: 100px; margin-left: 10px;"}
            ),
        ]
        super().__init__(widgets, attrs)

    def decompress(self, value):
        """Разбивает DateRange на две даты."""
        if value:
            if hasattr(value, "lower") and hasattr(value, "upper"):
                return [
                    value.lower.strftime("%d.%m.%Y") if value.lower else "",
                    value.upper.strftime("%d.%m.%Y") if value.upper else "",
                ]
        return ["", ""]


class DatesFormMixin(ModelForm):
    """Класс, посвящённый работе с `DateRange`"""

    class Meta:
        exclude = ["single_date"]
        widgets = {
            "dates": RangeWidget(AdminDateWidget()),
            "formatted_dates": ReadonlyDateRangeWidget(), #! Не работает
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        obj = self.instance
        if obj:
            if not obj.dates:
                self.initial["dates"] = DateRange(obj.single_date, obj.single_date)

    def save(self, commit=True):
        dates = self.instance.dates
        if dates and dates.lower and dates.upper:
            # Если обе даты одинаковые, создаем корректный DateRange
            if dates.lower == dates.upper:
                self.single_date = dates.lower

        return super().save(commit)
