from dal import autocomplete, widgets
from django import forms
from django.contrib import admin
from django.contrib.admin.widgets import AdminDateWidget
from django.contrib.postgres.forms import RangeWidget
from django.forms import ModelForm, ValidationError
from polymorphic.admin import PolymorphicInlineSupportMixin, StackedPolymorphicInline

from core.abstraction.abstractForms import DatesFormMixin
from core.abstraction.abstractModels import current_year

widgets.forms.TextInput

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
    StateAssignment,
)


class GrantForm(DatesFormMixin, ModelForm):
    class Meta:
        model = Grant
        exclude = ["single_date"]
        widgets = {
            "dates": RangeWidget(AdminDateWidget()),
        }


class StateAssignmentForm(ModelForm):
    class Meta:
        model = StateAssignment
        fields = "__all__"
        # widgets = {
        #     "assignment_term": RangeWidget(AdminDateWidget()),
        # }


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    search_fields = ["name"]  # Поля, по которым будет выполняться поиск
    list_display = ["name"]  # Отображаемые поля в списке


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    autocomplete_fields = [
        "department_at_moment",
        "employee",
    ]


@admin.register(StateAssignment)
class StateAssignmentAdmin(admin.ModelAdmin):
    form = StateAssignmentForm
    search_fields = [
        "name",
        "index",
        "subindex"
    ]


@admin.register(Grant)
class GrantAdmin(admin.ModelAdmin):
    form = GrantForm
    search_fields = [
        "name",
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

    # class Media:
    #     js = (
    #         "admin/js/jquery.init.js",
    #         "js/journaltypeassignment_resetLevel_admin.js",
    #     )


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

    # class Media:
    #     js = (
    #         "admin/js/jquery.init.js",
    #         "js/journaltypeassignment_resetLevel_admin.js",
    #     )


class HasValueCriteriaForm(forms.ModelForm):
    class Meta:
        model = HasValueCriteria
        exclude = ["year", "attribute_name"]
        widgets = {
            "content_type": autocomplete.ModelSelect2(
                url="content_type-autocomplete",
                attrs={"data-allow-clear": "false"},
            ),
            "verbose_attribute_name": autocomplete.Select2(
                url="attribute-autocomplete",  # Имя URL из urls.py
                forward=["content_type"],  # Имя поля, значение которого нужно передать
                attrs={"data-allow-clear": "false"},
            ),
        }

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "js/HasValueCriteriaInline_admin.js",
        )


class CPPSRateForm(forms.ModelForm):
    request = None

    class Meta:
        model = CPPSRate
        fields = "__all__"

    def clean(self):
        cleaned_data = super().clean()
        if self.instance.pk:
            # Объект уже создан. Не нужна проверка на уникальность
            return cleaned_data
        c_year = current_year()
        # user = self.request.user

        # Ищем существующий отчёт с такими же параметрами
        qs = CPPSRate.objects.filter(year=c_year)
        # При редактировании исключаем текущий объект
        qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise ValidationError(f"Параметры КБПР за {c_year} уже существуют.")
        return cleaned_data


CRITERIA_COMMON_FIELDS: list[str] = []


class CriteriaInline(StackedPolymorphicInline):
    class JournalLevelCriteriaInline(StackedPolymorphicInline.Child):
        model = JournalLevelCriteria
        # fields = CRITERIA_COMMON_FIELDS + []  # type: ignore
        autocomplete_fields = ["journal_type", "journal_level"]
        form = JournalLevelCriteriaForm

    class HasValueCriteriaInline(StackedPolymorphicInline.Child):
        model = HasValueCriteria
        # fields = CRITERIA_COMMON_FIELDS + []  # type: ignore
        autocomplete_fields = ["content_type", "attribute_name"]
        form = HasValueCriteriaForm

    model = Criteria
    child_inlines = (
        JournalLevelCriteriaInline,
        HasValueCriteriaInline,
    )  # type: ignore


@admin.register(JournalTypeLevel)
class JournalTypeLevelAdmin(admin.ModelAdmin):
    list_display = ["name", "journal_type"]
    search_fields = [
        "name"
    ]
    list_filter = ["journal_type"]


@admin.register(Journal)
class JournalAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "issn",
        # "journal_type",
        # "level",
    ]
    search_fields = [
        "name",
        "issn",
    ]
    inlines = [JournalTypeAssignmentInline]


@admin.register(CPPSRate)
class CPPSRateAdmin(PolymorphicInlineSupportMixin, admin.ModelAdmin):
    exclude = ["year", "attribute_name"]
    list_display = ["year"]
    inlines = [CriteriaInline]

    form = CPPSRateForm

    def get_form(self, request, obj=..., change=..., **kwargs):
        form = super().get_form(request, obj, change, **kwargs)
        form.request = request
        return form

    def render_change_form(self, request, context, *args, **kwargs):
        # Добавляем mapping типов в контекст для JavaScript

        obj = kwargs.get("obj")

        if "add" not in request.path and "change" in request.path:
            mp = []
            for item in obj.criteria.all():
                if hasattr(item, "verbose_attribute_name"):
                    mp.append(item.attribute_name)

            context["changetype_labels"] = mp

        if obj:
            context["is_already_created"] = True
        else:
            context["is_already_created"] = False

        return super().render_change_form(request, context, *args, **kwargs)

    change_form_template = "admin/core/CPPSRate/change_form.html"

# admin.site.register(JournalTypeLevel)
