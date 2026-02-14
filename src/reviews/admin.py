from django import forms
from django.contrib import admin
from django.contrib.admin.widgets import AdminDateWidget
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.contrib.admin import ModelAdmin

from core.abstraction.abstractAdmin import CleanAbstractAdmin, AbstractAdmin
from core.abstraction.abstractInlines import RLSInlineMixin
from core.authorAdmin import AuthorInline as BaseAuthorInline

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
    year = forms.IntegerField(
        label="Год публикации",
        min_value=MIN_YEAR,
        max_value=MAX_YEAR,
    )

    class Meta:
        model = ScientificWork
        fields = ("year", "authors", "journal")
        # widgets = {
        #     "authors": forms.Textarea(attrs={"rows": 3, "cols": 80}),
        # }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Если объект уже существует, заполняем поле year из связанного Review
        if self.instance and self.instance.pk and self.instance.review:
            self.fields["year"].initial = self.instance.review.year

    # def clean(self):
    #     cleaned_data = super().clean()
    #     authors = cleaned_data.get("authors")
    #     journal = cleaned_data.get("journal")

    #     if not authors and not journal:
    #         raise ValidationError("Необходимо указать либо авторов, либо журнал")

    #     return cleaned_data


@admin.register(ScientificWork)
class ScientificWorkAdmin(AbstractAdmin):
    form = ScientificWorkForm
    list_display = (
        "get_review_id",
        "get_year",
        "get_authors_preview",
        "journal",
        "get_review_authors_count",
    )
    search_fields = ("journal",)
    list_filter = ("publication__year",)

    change_form_template = "admin/reviews/ScientificWork/change_form.html"

    def render_change_form(self, request, context, *args, **kwargs):
        """Добавляем тип публикации в контекст даже в режиме readonly."""
        obj = kwargs.get("obj")

        if obj:
            context["can_edit"] = self._has_full_access(request, obj)

        return super().render_change_form(request, context, *args, **kwargs)

    # Используем кастомный AuthorInline для Review
    inlines = [ReviewAuthorInline]

    fieldsets = (
        (
            "Информация о научной работе",
            {
                "fields": ("year", "authors", "journal"),
            },
        ),
    )

    def get_review_authors_count(self, obj):
        """Количество авторов рецензии"""
        return obj.publication.get_authors().count()

    get_review_authors_count.short_description = "Авторов рецензии"  # type: ignore

    def get_review_id(self, obj):
        if obj.publication:
            return f"Рецензия #{obj.publication.id}"
        return "Нет рецензии"

    get_review_id.short_description = "ID рецензии"  # type: ignore

    def get_year(self, obj):
        if obj.publication:
            return obj.review.year
        return "Нет года"

    get_year.short_description = "Год"  # type: ignore

    def get_authors_preview(self, obj):
        if obj.authors:
            # Берем первых 50 символов для предпросмотра
            return obj.authors[:50] + "..." if len(obj.authors) > 50 else obj.authors
        return "Нет авторов"

    get_authors_preview.short_description = "Авторы работы"  # type: ignore

    def save_model(self, request, obj, form, change):
        """Создаем или обновляем связанный `Review` при сохранении `ScientificWork`"""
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
        """Удаление связанного `Review` при удалении `ScientificWork`"""
        if obj.review:
            obj.review.delete()
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        """
        Удаляем несколько объектов `Review`
        (при массовом удалении из админки)
        """
        for obj in queryset:
            obj.review.delete()

        # Удаляем все Review
        super().delete_queryset(request, queryset)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("review")


class DegreeWorkForm(forms.ModelForm):
    class Meta:
        model = DegreeWork
        fields = "__all__"
        widgets = {
            "defence_date": AdminDateWidget(),
        }


class DegreeWorkInline(RLSInlineMixin, admin.StackedInline):
    model = DegreeWork
    form = DegreeWorkForm
    extra = 1
    max_num = 1
    # can_delete = False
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
        exclude = ["created_by"]


class MastersWorkInline(RLSInlineMixin, admin.StackedInline):
    model = MastersWork
    form = MastersWorkForm
    extra = 1
    max_num = 1
    # can_delete = False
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
        fields = ("year", "work_type", "work_author", "work_name")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.review:
            self.fields["year"].initial = self.instance.review.year


@admin.register(QualifyingWork)
class QualifyingWorkAdmin(AbstractAdmin):
    form = QualifyingWorkForm
    list_display = (
        "get_review_id",
        "get_year",
        "work_type",
        "work_author",
        "work_name",
        "get_review_authors_count",
    )
    list_filter = ("work_type", "publication__year")
    search_fields = ("work_author", "work_name")

    # Используем кастомный AuthorInline для Review
    inlines = [ReviewAuthorInline, DegreeWorkInline, MastersWorkInline]

    def get_review_authors_count(self, obj):
        """Количество авторов рецензии"""
        return obj.review.get_authors().count()

    get_review_authors_count.short_description = "Авторов рецензии"  # type: ignore

    def get_formsets_with_inlines(self, request, obj=None):
        """Показываем только соответствующий инлайн в зависимости от work_type"""
        formsets_with_inlines = super().get_formsets_with_inlines(request, obj)

        if obj:
            filtered_formsets = []
            for formset, inline in formsets_with_inlines:
                # Всегда показываем ReviewAuthorInline
                if isinstance(inline, ReviewAuthorInline):
                    filtered_formsets.append((formset, inline))
                elif isinstance(inline, DegreeWorkInline) and obj.work_type == "degree":
                    filtered_formsets.append((formset, inline))
                elif (
                    isinstance(inline, MastersWorkInline) and obj.work_type == "masters"
                ):
                    filtered_formsets.append((formset, inline))
            return filtered_formsets

        return formsets_with_inlines

    def get_review_id(self, obj):
        if obj.review:
            return f"Рецензия #{obj.review.id}"
        return "Нет рецензии"

    get_review_id.short_description = "ID рецензии"  # type: ignore

    def get_year(self, obj):
        if obj.review:
            return obj.review.year
        return "Нет года"

    get_year.short_description = "Год"  # type: ignore

    def save_model(self, request, obj, form, change):
        """Создаем или обновляем связанный `Review` при сохранении `QualifyingWork`"""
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
        """Удаление связанного `Review` при удалении `QualifyingWork`"""
        if obj.review:
            obj.review.delete()
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        """
        Удаляем несколько объектов `Review`
        (при массовом удалении из админки)
        """
        for obj in queryset:
            obj.review.delete()

        # Удаляем все Review
        super().delete_queryset(request, queryset)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("review")

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "js/qualifying_work_admin.js",
        )

    def render_change_form(self, request, context, *args, **kwargs):
        """Добавляем тип публикации в контекст даже в режиме readonly."""
        obj = kwargs.get("obj")

        # Добавляем тип публикации в контекст
        if obj:
            context["is_already_created"] = True
            context["work_type_value"] = obj.work_type
            context["can_edit"] = self._has_full_access(request, obj)

        else:
            context["is_already_created"] = False

        return super().render_change_form(request, context, *args, **kwargs)

    change_form_template = "admin/reviews/QualifyingWork/change_form.html"


@admin.register(DissertationCouncil)
class DissertationCouncilAdmin(ModelAdmin):
    # Диссертационный совет может редактировать кто угодно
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
class ReviewAdmin(AbstractAdmin):
    list_display = (
        "id",
        "publication_type",
        "year",
        "get_linked_object",
        "get_authors_count",
    )
    list_filter = ("publication_type", "year")
    search_fields = ("year",)
    readonly_fields = (
        "id",
        "publication_type",
        "year",
        "get_linked_object_link",
        "get_authors_list",
    )

    def get_authors_count(self, obj):
        """Количество `AuthorObject`, привязанных к `Review`"""
        return obj.get_authors().count()

    get_authors_count.short_description = "Кол-во авторов"  # type: ignore

    def get_authors_list(self, obj):
        """Список авторов, привязанных к `Review`"""
        authors = obj.get_authors()
        if authors.exists():
            author_items = []
            for author in authors:
                if hasattr(author, "employee") and author.employee:
                    url = reverse(
                        "admin:users_customuser_change", args=[author.employee.pk]
                    )
                    item_html = f'<li><a href="{url}">{author.employee}</a></li>'
                else:
                    item_html = f"<li>{author}</li>"
                author_items.append(item_html)

            # Объединяем все элементы в одну строку
            all_items = "".join(author_items)
            return mark_safe(f"<ul>{all_items}</ul>")
        return "Нет авторов"

    get_authors_list.short_description = "Авторы рецензии"  # type: ignore

    def get_linked_object(self, obj):
        """Отображает связанный объект в списке"""
        if obj.review_type == "scientific" and hasattr(obj, "scientific_work"):
            url = f"/admin/reviews/scientificwork/{obj.scientific_work.pk}/"
            text = f"Научная работа: {obj.scientific_work.journal or 'Монография'}"
            return format_html('<a href="{}">{}</a>', url, text)
            # return f""
        elif obj.review_type == "qualifying" and hasattr(obj, "qualifying_work"):
            url = f"/admin/reviews/qualifyingwork/{obj.qualifying_work.pk}/"
            text = f"Квалификационная работа: {obj.qualifying_work.work_name}"
            return format_html('<a href="{}">{}</a>', url, text)
        return "Нет связанного объекта"

    get_linked_object.short_description = "Связанный объект"  # type: ignore

    def get_linked_object_link(self, obj):
        """Ссылка на редактирование связанного объекта"""
        if obj.review_type == "scientific" and hasattr(obj, "scientific_work"):
            url = f"/admin/reviews/scientificwork/{obj.scientific_work.pk}/"
            return format_html(
                '<a href="{}" class="button">Редактировать научную работу</a>', url
            )
        elif obj.review_type == "qualifying" and hasattr(obj, "qualifying_work"):
            url = f"/admin/reviews/qualifyingwork/{obj.qualifying_work.pk}/"
            return format_html(
                '<a href="{}" class="button">Редактировать квалификационную работу</a>',
                url,
            )
        return "Нет связанного объекта"

    get_linked_object_link.short_description = "Действие"  # type: ignore

    def has_add_permission(self, request):
        """Запрещаем создание `Review` напрямую"""
        return False

    def has_change_permission(self, request, obj=None):
        """Запрещаем изменение `Review` напрямую"""
        return False

    fieldsets = (
        (
            "Информация о рецензии",
            {
                "fields": ("id", "review_type", "year", "get_linked_object_link"),
            },
        ),
        (
            "Авторы рецензии",
            {
                "fields": ("get_authors_list",),
                # "classes": ("collapse",),
            },
        ),
    )


# @admin.register(MastersWork)
# class MastersWorkAdmin(AbstractAdmin):
#     form = MastersWorkForm
#     list_display = ("get_qualifying_work", "university")
#     search_fields = (
#         "qualifying_work__author",
#         "qualifying_work__work_name",
#         "university",
#     )

#     def get_qualifying_work(self, obj):
#         return f"{obj.qualifying_work.work_name} ({obj.qualifying_work.author})"

#     get_qualifying_work.short_description = "Квалификационная работа"

#     def has_add_permission(self, request):
#         """Запрещаем создание `Review` напрямую"""
#         return False

#     def has_change_permission(self, request, obj=None):
#         """Запрещаем изменение `Review` напрямую"""
#         return False

#     def get_queryset(self, request):
#         return super().get_queryset(request).select_related("qualifying_work__review")
