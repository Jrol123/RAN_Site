from django.contrib import admin
from django.contrib.admin.widgets import AdminDateWidget
from django.contrib.postgres.forms import RangeWidget
from django.forms import ModelForm

from core.abstraction.abstractForms import DatesFormMixin

from .models import Author, Department, Grant, Journal, JournalType, Quartile


class GrantForm(DatesFormMixin, ModelForm):
    class Meta:
        model = Grant
        fields = "__all__"
        widgets = {
            "grant_term": RangeWidget(AdminDateWidget()),
        }


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    search_fields = ["name"]  # Поля, по которым будет выполняться поиск
    list_display = ["name"]  # Отображаемые поля в списке


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    autocomplete_fields = [
        "department_at_moment",
        "employee",
    ]  # Включение автодополнения


@admin.register(Grant)
class GrantAdmin(admin.ModelAdmin):
    form = GrantForm
    search_fields = ["index_grant",]


@admin.register(JournalType)
class JournalTypeAdmin(admin.ModelAdmin):
    search_fields = ["name",]


@admin.register(Quartile)
class QuartileAdmin(admin.ModelAdmin):
    search_fields = ["name",]


@admin.register(Journal)
class JournalAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "journal_type",
        "quartile",
    ]
    search_fields = ["name"]

    autocomplete_fields = ["journal_type", "quartile"]
