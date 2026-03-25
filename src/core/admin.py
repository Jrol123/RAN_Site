from dal import autocomplete
from django import forms
from django.contrib import admin
from django.contrib.admin.widgets import AdminDateWidget
from django.contrib.postgres.forms import RangeWidget
from django.forms import ModelForm
from polymorphic.admin import PolymorphicInlineSupportMixin, StackedPolymorphicInline

from core.abstraction.abstractForms import DatesFormMixin

from .models import (
    Author,
    CPPSRate,
    Criteria,
    Department,
    Grant,
    HasValueCriteria,
    Journal,
    JournalLevelCriteria,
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


class JournalLevelCriteriaForm(forms.ModelForm):
    class Meta:
        model = JournalLevelCriteria
        fields = "__all__"
        widgets = {
            "level": autocomplete.ModelSelect2Multiple(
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


class HasValueCriteriaForm(forms.ModelForm):
    class Meta:
        model = HasValueCriteria
        fields = "__all__"
        widgets = {
            "attribute_name": autocomplete.Select2Multiple(
                url="attribute-autocomplete",  # Имя URL из urls.py
                forward=["content_type"],  # Имя поля, значение которого нужно передать
                attrs={"data-allow-clear": "false"},
            ),
            "content_type": autocomplete.ModelSelect2Multiple(
                url="content_type-autocomplete",
                attrs={"data-allow-clear": "false"},
            )
        }


CRITERIA_COMMON_FIELDS: list[str] = []


class CriteriaInline(StackedPolymorphicInline):
    class JournalLevelCriteriaInline(StackedPolymorphicInline.Child):
        model = JournalLevelCriteria
        # fields = CRITERIA_COMMON_FIELDS + []  # type: ignore
        autocomplete_fields = ["journal_type", "journal_level"]
        form = JournalLevelCriteriaForm

    class HasValueCriteriaInline(StackedPolymorphicInline.Child):
        model = HasValueCriteria
        autocomplete_fields = ["content_type", "attribute_name"]
        form = HasValueCriteriaForm

    model = Criteria
    child_inlines = (
        JournalLevelCriteriaInline,
        HasValueCriteriaInline,
    )  # type: ignore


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
class CPPSRateAdmin(PolymorphicInlineSupportMixin, admin.ModelAdmin):
    exclude = ["year"]
    list_display = ["year"]
    inlines = [CriteriaInline]
