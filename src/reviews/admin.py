from django import forms
from django.contrib import admin
from django.contrib.admin.widgets import AdminDateWidget
from django.contrib.postgres.forms import DateRangeField, RangeWidget

from .models import (
    Review,
    ScientificWork,
    QualifyingWork,
    DegreeWork,
    DissertationCouncil,
    MastersWork,
)


class DateInput(forms.DateInput):
    input_type = "date"  # Активирует встроенный в браузер календарь


class ScientificWorkForm(forms.ModelForm):
    """Форма для научной работы с валидацией"""

    class Meta:
        model = ScientificWork
        fields = "__all__"

    # def clean(self):
    #     cleaned_data = super().clean()
    #     authors = cleaned_data.get("authors")
    #     journal = cleaned_data.get("journal")

    #     # Проверка, что заполнено хотя бы одно поле
    #     if not authors and not journal:
    #         raise forms.ValidationError(
    #             "Необходимо указать либо авторов (для монографии), "
    #             "либо журнал (для статьи)"
    #         )

    # return cleaned_data


class QualifyingWorkInline(admin.StackedInline):
    """Инлайн для квалификационной работы"""

    model = QualifyingWork
    extra = 1
    can_delete = False
    fields = ("author", "work_name")

    classes = ("qualifying-work-inline",)


class DegreeWorkForm(forms.ModelForm):
    """Форма для диссертационной работы"""

    class Meta:
        model = DegreeWork
        fields = "__all__"
        widgets = {
            "defence_date": DateInput(),
        }


class DegreeWorkInline(admin.StackedInline):
    """Инлайн для диссертационной работы"""

    model = DegreeWork
    form = DegreeWorkForm
    extra = 1
    can_delete = False
    fields = ("degree", "type_work", "defence_date", "dissertation_council_id")

    classes = ("degree-work-inline",)


class DissertationCouncilInline(admin.StackedInline):
    """Инлайн для диссертационного совета"""

    model = DissertationCouncil
    extra = 1
    can_delete = False
    fields = ("council_id", "organization")

    classes = ("dissertation-council-inline",)


class MastersWorkInline(admin.StackedInline):
    """Инлайн для магистерской работы"""

    model = MastersWork
    extra = 1
    can_delete = False
    fields = ("university",)

    classes = ("masters-work-inline",)


class ScientificWorkInline(admin.StackedInline):
    """Инлайн для научной работы (статья/монография)"""

    model = ScientificWork
    form = ScientificWorkForm
    # inlines = [MastersWorkInline]
    extra = 1
    can_delete = False
    fields = ("authors", "journal")

    classes = ("scientific-work-inline",)


# @admin.register(Review)
# class ReviewAdmin(admin.ModelAdmin):
#     """Админка для рецензий"""

#     # list_display = ("id", "year", "get_review_type", "get_work_info")
#     list_filter = ("year",)
#     search_fields = (
#         "scientificwork__authors",
#         "scientificwork__journal",
#         "qualifyingwork__author",
#         "qualifyingwork__work_name",
#     )

#     # Шаблон для изменения формы
#     # change_form_template = "admin/reviews/review/change_form.html"

#     # Определяем инлайны
#     inlines = [
#         ScientificWorkInline,
#         QualifyingWorkInline,
#         # MastersWorkInline
#     ]

#     # def get_fieldsets(self, request, obj=None):
#     #     """Разделяем поля на группы"""
#     #     fieldsets = (
#     #         (
#     #             "Основная информация",
#     #             {
#     #                 "fields": ("year",),
#     #                 "description": "Укажите год рецензии",
#     #             },
#     #         ),
#     #     )
#     #     return fieldsets

#     def get_work_info(self, obj):
#         """Возвращает информацию о работе, на которую написана рецензия"""
#         try:
#             if hasattr(obj, "scientificwork"):
#                 sci_work = obj.scientificwork
#                 if sci_work.authors:
#                     return f"Монография: {sci_work.authors[:50]}..."
#                 elif sci_work.journal:
#                     return f"Статья: {sci_work.journal[:50]}..."
#         except ScientificWork.DoesNotExist:
#             pass

#         try:
#             if hasattr(obj, "qualifyingwork"):
#                 qual_work = obj.qualifyingwork
#                 return f"{qual_work.work_name[:50]}... ({qual_work.author})"
#         except QualifyingWork.DoesNotExist:
#             pass

#         return "Не указана"

#     get_work_info.short_description = "Работа"

#     def get_review_type(self, obj):
#         """Определяет тип рецензии"""
#         if hasattr(obj, "scientificwork"):
#             return "Научная работа"
#         elif hasattr(obj, "qualifyingwork"):
#             qual_work = obj.qualifyingwork
#             if hasattr(qual_work, "degreework"):
#                 return "Диссертация"
#             elif hasattr(qual_work, "masterswork"):
#                 return "Магистерская работа"
#             return "Квалификационная работа"
#         return "Не определен"

#     get_review_type.short_description = "Тип рецензии"

#     def get_formsets_with_inlines(self, request, obj=None):
#         """Фильтруем инлайн-формы в зависимости от существующих связей"""
#         formsets_with_inlines = super().get_formsets_with_inlines(request, obj)

#         if obj:
#             # Если есть научная работа, скрываем квалификационную и наоборот
#             filtered_formsets = []

#             has_scientific = hasattr(obj, "scientificwork")
#             has_qualifying = hasattr(obj, "qualifyingwork")

#             for formset, inline in formsets_with_inlines:
#                 if isinstance(inline, ScientificWorkInline) and not has_qualifying:
#                     filtered_formsets.append((formset, inline))
#                 elif isinstance(inline, QualifyingWorkInline) and not has_scientific:
#                     filtered_formsets.append((formset, inline))

#             return filtered_formsets

#         return formsets_with_inlines

#     class Media:
#         js = (
#             "admin/js/jquery.init.js",
#             # "js/review_admin.js",
#         )

#     # fields = ("year",)

#     # def save_related(self, request, form, formsets, change):
#     #     """
#     #     Вызывается после сохранения всех инлайнов.
#     #     Можно добавить дополнительную логику обработки связей.
#     #     """
#     #     super().save_related(request, form, formsets, change)

#     # Здесь можно добавить дополнительную логику,
#     # например, проверку корректности данных


@admin.register(QualifyingWork)
class QualifyingWorkAdmin(admin.ModelAdmin):
    """Админка для квалификационных работ"""

    # list_display = ("id", "author", "work_name", "get_review_year")
    list_filter = ("review__year",)
    search_fields = ("author", "work_name", "review__id")

    # Определяем инлайны для связанных моделей
    inlines = [
        DegreeWorkInline,
        MastersWorkInline,
    ]

    def get_review_year(self, obj):
        """Возвращает год рецензии"""
        return obj.review.year if obj.review else "—"

    get_review_year.short_description = "Год рецензии"

    def get_formsets_with_inlines(self, request, obj=None):
        """Фильтруем инлайн-формы в зависимости от типа работы"""
        formsets_with_inlines = super().get_formsets_with_inlines(request, obj)

        if obj:
            filtered_formsets = []

            has_degree = hasattr(obj, "degreework")
            has_masters = hasattr(obj, "masterswork")

            for formset, inline in formsets_with_inlines:
                if isinstance(inline, DegreeWorkInline) and not has_masters:
                    filtered_formsets.append((formset, inline))
                elif isinstance(inline, MastersWorkInline) and not has_degree:
                    filtered_formsets.append((formset, inline))

            return filtered_formsets

        return formsets_with_inlines

    def get_fieldsets(self, request, obj=None):
        """Разделяем поля на группы"""
        fieldsets = (
            (
                "Основная информация",
                {
                    "fields": ("review", "author", "work_name"),
                    "description": "Основная информация о квалификационной работе",
                },
            ),
        )
        return fieldsets

    fields = ("review", "author", "work_name")


# @admin.register(DegreeWork)
class DegreeWorkAdmin(admin.ModelAdmin):
    """Админка для диссертационных работ"""

    # list_display = (
    #     "id",
    #     "degree",
    #     "type_work",
    #     "defence_date",
    #     "dissertation_council_id",
    #     "get_author",
    # )
    list_filter = ("degree", "type_work", "defence_date")
    search_fields = ("qualifyingwork__author", "qualifyingwork__work_name")

    def get_author(self, obj):
        """Возвращает автора работы"""
        return obj.qualifyingwork.author if obj.qualifyingwork else "—"

    get_author.short_description = "Автор"

    form = DegreeWorkForm


# @admin.register(MastersWork)
class MastersWorkAdmin(admin.ModelAdmin):
    """Админка для магистерских работ"""

    # list_display = ("id", "university", "get_author", "get_work_name")
    list_filter = ("university",)
    search_fields = (
        "qualifyingwork__author",
        "qualifyingwork__work_name",
        "university",
    )

    def get_author(self, obj):
        """Возвращает автора работы"""
        return obj.qualifyingwork.author if obj.qualifyingwork else "—"

    get_author.short_description = "Автор"

    def get_work_name(self, obj):
        """Возвращает название работы"""
        return obj.qualifyingwork.work_name if obj.qualifyingwork else "—"

    get_work_name.short_description = "Название работы"


@admin.register(DissertationCouncil)
class DissertationCouncilAdmin(admin.ModelAdmin):
    """Админка для диссертационных советов"""

    # list_display = ("council", "council_id", "organization")
    list_filter = ("organization",)
    search_fields = ("organization", "council_id")
