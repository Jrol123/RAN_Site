from django import forms
from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from core.admin import AuthorInline as BaseAuthorInline

from .models import (
    DegreeWork,
    DissertationCouncil,
    MastersWork,
    QualifyingWork,
    Review,
    ScientificWork,
)

MIN_YEAR = 2000
MAX_YEAR = 9999


class DateInput(forms.DateInput):
    input_type = "date"


class ReviewAuthorInline(BaseAuthorInline):
    """
    Кастомный `AuthorInline`, который работает с `Review`,
    но отображается в админках `ScientificWork` и `QualifyingWork`
    """

    # def get_formset(self, request, obj=None, **kwargs):
    #     """
    #     Переопределяем formset, чтобы он работал с Review как content_object
    #     """
    #     formset = super().get_formset(request, obj, **kwargs)

    #     # Если у нас есть объект (ScientificWork или QualifyingWork), получаем связанный Review
    #     if obj and hasattr(obj, "review"):
    #         self.parent_obj = obj.review
    #     else:
    #         self.parent_obj = None

    #     return formset

    # def save_new_instance(self, request, instance, form, commit=True):
    #     """
    #     Сохраняем новую запись Author, привязывая её к Review
    #     """
    #     if self.parent_obj:
    #         # Привязываем автора к Review
    #         instance.content_type = ContentType.objects.get_for_model(self.parent_obj)
    #         instance.object_id = self.parent_obj.id

    #     if commit:
    #         instance.save()

    #     form.save_m2m()
    #     return instance

    # def get_queryset(self, request):
    #     """
    #     Возвращаем авторов, привязанных к Review
    #     """
    #     if hasattr(self, "parent_obj") and self.parent_obj:
    #         content_type = ContentType.objects.get_for_model(self.parent_obj)
    #         return Author.objects.filter(
    #             content_type=content_type, object_id=self.parent_obj.id
    #         )
    #     return Author.objects.none()


class ScientificWorkForm(forms.ModelForm):
    class Meta:
        model = ScientificWork
        fields = ("journal", "authors")

    # def clean(self):
    #     cleaned_data = super().clean()
    #     authors = cleaned_data.get("authors")
    #     journal = cleaned_data.get("journal")

    #     if not authors and not journal:
    #         raise ValidationError(
    #             "Для научной работы необходимо указать либо авторов, либо журнал"
    #         )

    #     return cleaned_data


class ScientificWorkInline(admin.StackedInline):
    model = ScientificWork
    form = ScientificWorkForm
    extra = 1
    max_num = 1
    can_delete = True
    fields = ("journal", "authors")
    classes = ("scientific-work-inline",)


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
        min_value=MIN_YEAR,
        max_value=MAX_YEAR,
        help_text="Год публикации рецензируемой работы",
    )

    class Meta:
        model = QualifyingWork
        fields = ("year", "work_type", "author", "work_name")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.review:
            self.fields["year"].initial = self.instance.review.year


class QualifyingWorkInline(admin.StackedInline):
    model = QualifyingWork
    form = QualifyingWorkForm
    extra = 1
    max_num = 1
    can_delete = True
    fields = ("work_type", "author", "work_name")
    classes = ("qualifying-work-inline",)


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


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ("review_type", "year")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Делаем поле review_type обязательным при создании
        if not self.instance.pk:
            self.fields["review_type"].required = True


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    form = ReviewForm
    list_display = (
        "id",
        "review_type",
        "year",
        "get_linked_object",
        "get_authors_count",
    )
    list_filter = ("review_type", "year")
    search_fields = ("year",)

    inlines = [
        ScientificWorkInline,
        QualifyingWorkInline,
        DegreeWorkInline,
        MastersWorkInline,
    ]

    # Поля, которые можно редактировать
    fields = ("review_type", "year")

    def get_inlines(self, request, obj=None):
        """
        Возвращаем инлайны в зависимости от типа Review
        """
        if not obj:
            return [ScientificWorkInline, QualifyingWorkInline]

        if obj.review_type == "scientific":
            return [ScientificWorkInline]
        elif obj.review_type == "qualifying":
            return [QualifyingWorkInline, DegreeWorkInline, MastersWorkInline]

        return []

    def get_formsets_with_inlines(self, request, obj=None):
        """
        Фильтруем инлайны внутри QualifyingWork в зависимости от work_type
        """
        formsets_with_inlines = super().get_formsets_with_inlines(request, obj)
        if not obj:
            return formsets_with_inlines

        if obj.review_type == "qualifying" and hasattr(obj, "qualifying_work"):
            filtered_formsets = []
            for formset, inline in formsets_with_inlines:
                if isinstance(inline, ScientificWorkInline):
                    # Не показываем ScientificWork для qualifying рецензий
                    continue
                elif isinstance(inline, DegreeWorkInline):
                    # Показываем только если work_type == 'degree'
                    if obj.qualifying_work.work_type == "degree":
                        filtered_formsets.append((formset, inline))
                elif isinstance(inline, MastersWorkInline):
                    # Показываем только если work_type == 'masters'
                    if obj.qualifying_work.work_type == "masters":
                        filtered_formsets.append((formset, inline))
                else:
                    # Все остальные инлайны показываем
                    filtered_formsets.append((formset, inline))

            return filtered_formsets

    def save_model(self, request, obj, form, change):
        """Сохранение модели Review"""
        super().save_model(request, obj, form, change)

        # Если это новая рецензия и у нас уже есть inline данные,
        # нужно связать их с этим Review
        if not change:
            # Эта логика будет обработана автоматически через inline forms
            pass

    def save_formset(self, request, form, formset, change):
        """
        Сохранение inline форм
        """
        instances = formset.save(commit=False)

        for instance in instances:
            if isinstance(instance, (ScientificWork, QualifyingWork)):
                # Связываем работу с Review
                instance.review = form.instance
                instance.save()
            elif isinstance(instance, (DegreeWork, MastersWork)):
                # Для DegreeWork и MastersWork связь уже установлена через QualifyingWork
                instance.save()

        formset.save_m2m()

        # Удаляем отмеченные для удаления объекты
        for obj in formset.deleted_objects:
            obj.delete()

    def get_authors_count(self, obj):
        """Количество авторов, привязанных к Review"""
        return obj.get_authors().count()

    get_authors_count.short_description = "Кол-во авторов"

    def get_linked_object(self, obj):
        """Отображает связанный объект в списке"""
        if obj.review_type == "scientific" and hasattr(obj, "scientific_work"):
            url = reverse(
                "admin:reviews_scientificwork_change", args=[obj.scientific_work.pk]
            )
            text = f"Научная работа: {obj.scientific_work.journal or 'Монография'}"
            return format_html('<a href="{}">{}</a>', url, text)
        elif obj.review_type == "qualifying" and hasattr(obj, "qualifying_work"):
            url = reverse(
                "admin:reviews_qualifyingwork_change", args=[obj.qualifying_work.pk]
            )
            text = f"Квалификационная работа: {obj.qualifying_work.work_name}"
            return format_html('<a href="{}">{}</a>', url, text)
        return "Нет связанного объекта"

    get_linked_object.short_description = "Связанный объект"

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .prefetch_related("scientific_work", "qualifying_work")
        )

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "js/review_admin.js",  # Будет управлять видимостью инлайнов
        )

# Возможно, это поможет: https://bhomnick.net/django-admin-inlines-for-non-related-models/
