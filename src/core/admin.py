from dal import autocomplete
from django import forms
from django.contrib import admin
from django.contrib.admin.widgets import AdminDateWidget
from django.contrib.postgres.forms import RangeWidget
from django.forms import ModelForm

from core.abstraction.abstractForms import DatesFormMixin

from .models import (
    Author,
    CPPSRate,
    Department,
    Grant,
    Journal,
    JournalType,
    JournalTypeAssignment,
    JournalTypeLevel,
)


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
    search_fields = [
        "index_grant",
    ]


@admin.register(JournalType)
class JournalTypeAdmin(admin.ModelAdmin):
    search_fields = [
        "name",
    ]


class JournalTypeAssignmentForm(forms.ModelForm):
    class Meta:
        model = JournalTypeAssignment
        fields = "__all__"
        widgets = {
            "level": autocomplete.ModelSelect2(
                url="level-autocomplete",  # Имя URL из urls.py
                forward=["journal_type"],  # Имя поля, значение которого нужно передать
                attrs={"data-allow-clear": "false"},
            )
        }

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "js/journaltypeassignment_resetLevel_admin.js",
        )


class JournalTypeAssignmentInline(admin.TabularInline):
    model = JournalTypeAssignment
    form = JournalTypeAssignmentForm
    min_num = 1
    extra = 0

    autocomplete_fields = ["journal_type", "level"]


@admin.register(JournalTypeLevel)
class JournalTypeLevelAdmin(admin.ModelAdmin):
    search_fields = [
        "name",
    ]


@admin.register(Journal)
class JournalAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        # "journal_type",
        # "level",
    ]
    search_fields = ["name"]
    inlines = [JournalTypeAssignmentInline]
    

@admin.register(CPPSRate)
class CPPSRateAdmin(admin.ModelAdmin):
    pass
