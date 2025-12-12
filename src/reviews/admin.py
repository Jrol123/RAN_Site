from django import forms
from django.contrib import admin
from django.contrib.admin.widgets import AdminDateWidget
from django.contrib.postgres.forms import DateRangeField, RangeWidget
from django.core.exceptions import ValidationError
from django.utils.html import format_html

from core.admin import AuthorInline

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
    year = forms.IntegerField(
        label="Год публикации",
        min_value=2022,
        max_value=2122,
        help_text="Год публикации рецензируемой работы",
    )

    class Meta:
        model = ScientificWork
        fields = ("year", "authors", "journal")
        widgets = {
            "authors": forms.Textarea(attrs={"rows": 3, "cols": 80}),
        }

    def clean(self):
        cleaned_data = super().clean()
        authors = cleaned_data.get("authors")
        journal = cleaned_data.get("journal")

        if not authors and not journal:
            raise ValidationError("Необходимо указать либо авторов, либо журнал")

        return cleaned_data


@admin.register(ScientificWork)
class ScientificWorkAdmin(admin.ModelAdmin):
    form = ScientificWorkForm
    list_display = ("get_review_id", "get_year", "get_authors_preview", "journal")
    search_fields = ("journal",)
    list_filter = ("review__year",)

    fieldsets = (
        (
            "Информация о научной работе",
            {
                "fields": ("year", "authors", "journal"),
                "description": "Заполните информацию о рецензируемой научной работе",
            },
        ),
    )

    def get_review_id(self, obj):
        return f"Рецензия #{obj.review.id}"

    get_review_id.short_description = "ID рецензии"

    def get_year(self, obj):
        return obj.review.year

    get_year.short_description = "Год"

    def get_authors_preview(self, obj):
        if obj.authors:
            # Берем первых 50 символов для предпросмотра
            return obj.authors[:50] + "..." if len(obj.authors) > 50 else obj.authors
        return "Нет авторов"

    get_authors_preview.short_description = "Авторы (предпросмотр)"

    def save_model(self, request, obj, form, change):
        """Создаем или обновляем связанный Review при сохранении ScientificWork"""
        year = form.cleaned_data.get("year")

        if not change:  # Создание нового объекта
            # Создаем Review
            review = Review.objects.create(review_type="scientific", year=year)
            obj.review = review
        else:  # Обновление существующего объекта
            # Обновляем год в связанном Review
            if obj.review:
                obj.review.year = year
                obj.review.save()

        super().save_model(request, obj, form, change)

    def delete_model(self, request, obj):
        """Удаляем связанный Review при удалении ScientificWork"""
        if obj.review:
            obj.review.delete()
        super().delete_model(request, obj)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("review")


class DegreeWorkForm(forms.ModelForm):
    class Meta:
        model = DegreeWork
        fields = "__all__"
        widgets = {
            "defence_date": DateInput(),
        }


class DegreeWorkInline(admin.StackedInline):
    model = DegreeWork
    form = DegreeWorkForm
    extra = 1
    max_num = 1
    can_delete = True
    fields = (
        "degree",
        "type_work",
        "defence_date",
        "dissertation_council",
    )
    classes = ("degree-work-inline",)


class MastersWorkForm(forms.ModelForm):
    class Meta:
        model = MastersWork
        fields = "__all__"


class MastersWorkInline(admin.StackedInline):
    model = MastersWork
    form = MastersWorkForm
    extra = 1
    max_num = 1
    can_delete = True
    fields = ("university",)
    classes = ("masters-work-inline",)


class QualifyingWorkForm(forms.ModelForm):
    year = forms.IntegerField(
        label="Год публикации",
        min_value=1900,
        max_value=2100,
        help_text="Год публикации рецензируемой работы",
    )

    class Meta:
        model = QualifyingWork
        fields = ("year", "work_type", "author", "work_name")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Если объект уже существует, заполняем поле year из связанного Review
        if self.instance and self.instance.pk and self.instance.review:
            self.fields["year"].initial = self.instance.review.year


@admin.register(QualifyingWork)
class QualifyingWorkAdmin(admin.ModelAdmin):
    form = QualifyingWorkForm
    list_display = ("get_review_id", "get_year", "work_type", "author", "work_name")
    list_filter = ("work_type", "review__year")
    search_fields = ("author", "work_name")

    inlines = [DegreeWorkInline, MastersWorkInline]

    def get_formsets_with_inlines(self, request, obj=None):
        """Показываем только соответствующий инлайн в зависимости от work_type"""
        formsets_with_inlines = super().get_formsets_with_inlines(request, obj)

        if obj:
            filtered_formsets = []
            for formset, inline in formsets_with_inlines:
                if isinstance(inline, DegreeWorkInline) and obj.work_type == "degree":
                    filtered_formsets.append((formset, inline))
                elif (
                    isinstance(inline, MastersWorkInline) and obj.work_type == "masters"
                ):
                    filtered_formsets.append((formset, inline))
            return filtered_formsets

        return formsets_with_inlines

    def get_review_id(self, obj):
        return f"Рецензия #{obj.review.id}"

    get_review_id.short_description = "ID рецензии"

    def get_year(self, obj):
        return obj.review.year

    get_year.short_description = "Год"

    def save_model(self, request, obj, form, change):
        """Создаем или обновляем связанный Review при сохранении QualifyingWork"""
        year = form.cleaned_data.get("year")

        if not change:  # Создание нового объекта
            # Создаем Review
            review = Review.objects.create(review_type="qualifying", year=year)
            obj.review = review
        else:  # Обновление существующего объекта
            # Обновляем год в связанном Review
            if obj.review:
                obj.review.year = year
                obj.review.save()

        super().save_model(request, obj, form, change)

    def delete_model(self, request, obj):
        """Удаляем связанный Review при удалении QualifyingWork"""
        if obj.review:
            obj.review.delete()
        super().delete_model(request, obj)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("review")

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "js/qualifying_work_admin.js",
        )


@admin.register(DissertationCouncil)
class DissertationCouncilAdmin(admin.ModelAdmin):
    list_display = ("id_council", "organization")
    search_fields = ("id_council", "organization")
    list_filter = ("organization",)

    fieldsets = (
        (
            "Информация о диссертационном совете",
            {
                "fields": ("id_council", "organization"),
                "description": "Заполните информацию о диссертационном совете",
            },
        ),
    )


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("id", "review_type", "year", "get_linked_object")
    list_filter = ("review_type", "year")
    search_fields = ("year",)
    readonly_fields = ("id", "review_type", "year", "get_linked_object_link")

    def get_linked_object(self, obj):
        """Отображает связанный объект в списке"""
        if obj.review_type == "scientific" and hasattr(obj, "scientific_work"):
            return f"Научная работа: {obj.scientific_work.journal or 'Монография'}"
        elif obj.review_type == "qualifying" and hasattr(obj, "qualifying_work"):
            return f"Квалификационная работа: {obj.qualifying_work.work_name}"
        return "Нет связанного объекта"

    get_linked_object.short_description = "Связанный объект"

    def get_linked_object_link(self, obj):
        """Ссылка на редактирование связанного объекта"""
        if obj.review_type == "scientific" and hasattr(obj, "scientific_work"):
            url = f"/admin/reviews/scientificwork/{obj.scientific_work.pk}/change/"
            return format_html('<a href="{}">Редактировать научную работу</a>', url)
        elif obj.review_type == "qualifying" and hasattr(obj, "qualifying_work"):
            url = f"/admin/reviews/qualifyingwork/{obj.qualifying_work.pk}/change/"
            return format_html(
                '<a href="{}">Редактировать квалификационную работу</a>', url
            )
        return "Нет связанного объекта"

    get_linked_object_link.short_description = "Действие"

    def has_add_permission(self, request):
        """Запрещаем создание Review напрямую"""
        return False

    def has_change_permission(self, request, obj=None):
        """Запрещаем изменение Review напрямую"""
        return False

    fieldsets = (
        (
            "Информация о рецензии",
            {
                "fields": ("id", "review_type", "year", "get_linked_object_link"),
            },
        ),
    )


@admin.register(MastersWork)
class MastersWorkAdmin(admin.ModelAdmin):
    form = MastersWorkForm
    list_display = ("get_qualifying_work", "university")
    search_fields = (
        "qualifying_work__author",
        "qualifying_work__work_name",
        "university",
    )

    def get_qualifying_work(self, obj):
        return f"{obj.qualifying_work.work_name} ({obj.qualifying_work.author})"

    get_qualifying_work.short_description = "Квалификационная работа"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("qualifying_work__review")
