from django import forms
from django.contrib.postgres.forms import DateRangeField
from django.contrib import admin
from django.contrib.admin.widgets import AdminDateWidget
from django.contrib.postgres.forms import RangeWidget

from core.admin import AuthorFieldInline, AuthorInline, AuthorWithoutRoleInline
from core.models import Author

from .models import Article, Collection, FieldResearchReport, Monograph, Publication

import logging

logging.basicConfig(
    filename="core.log",
    filemode="a",
    format="%(asctime)s,%(msecs)03d %(name)s %(levelname)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    level=logging.INFO,
)


class DateInput(forms.DateInput):
    input_type = "date"  # Это активирует встроенный в браузер календарь:cite[5]


class ArticleInline(admin.StackedInline):
    model = Article
    extra = 1  # Не показывать лишние пустые формы
    can_delete = False
    # Поля, которые будут отображаться в inline-форме
    fields = ("journal_name", "issue_number", "pages", "doi", "type_journal")

    classes = ("article-inline",)


class MonographInline(admin.StackedInline):
    model = Monograph
    extra = 1
    can_delete = False
    fields = ("isbn", "printing", "publisher", "chapter", "has_stamp")

    classes = ("monograph-inline",)


class FieldResearchReportForm(forms.ModelForm):
    dates = DateRangeField(widget=RangeWidget(AdminDateWidget()))

    class Meta:
        model = FieldResearchReport
        fields = "__all__"


class FieldResearchReportInline(admin.StackedInline):
    model = FieldResearchReport
    form = FieldResearchReportForm
    extra = 1
    can_delete = False

    classes = ("field_research_report-inline",)


class CollectionInline(admin.StackedInline):
    model = Collection
    extra = 1
    can_delete = False

    classes = ("collection-inline",)


@admin.register(Publication)
class PublicationAdmin(admin.ModelAdmin):

    list_display = ("id", "publication_type", "display_authors", "total_affiliation")

    change_form_template = "admin/publications/publication/change_form.html"

    inlines = [
        AuthorWithoutRoleInline,
        AuthorFieldInline,
        AuthorInline,
        ArticleInline,
        MonographInline,
        FieldResearchReportInline,
        CollectionInline,
    ]

    def get_fieldsets(self, request, obj=None):
        """Разделяем поля на две группы: до и после инлайна автора"""
        fieldsets = (
            (
                "Основная информация",
                {
                    "fields": (
                        "publication_type",
                        "grant",
                    ),
                    # "description": "Заполните основную информацию о публикации",
                },
            ),
            (
                "Дополнительная информация",
                {
                    "fields": (
                        "year_publication",
                        "quarter_publication",
                        "foreign_work",
                    ),
                    # "description": "Дополнительные параметры публикации",
                },
            ),
        )
        return fieldsets

    def display_authors(self, obj):
        """
        Возвращает строку со всеми авторами, привязанными к этой публикации.
        """
        authors = Author.objects.filter(
            content_type__model="publication", object_id=obj.id
        )
        # print(
        #     f"Отладочная информация: Публикация ID={obj.id}, Найдено авторов: {authors.count()}",
        #     flush=True,
        # )
        # for author in authors:
        #     print(f" - Автор: {author}, Сотрудник: {author.employee}", flush=True)

        author_names = [str(author.employee) for author in authors]
        return ", ".join(author_names) if author_names else "Нет авторов"

    # Добавьте короткое описание для заголовка столбца в админке
    display_authors.short_description = "Авторы"

    def save_related(self, request, form, formsets, change):
        """
        Вызывается после сохранения всех инлайнов (авторов).
        """
        super().save_related(request, form, formsets, change)

        form.instance.total_affiliation = form.instance.calculate_total_affiliation()
        form.instance.save(update_fields=["total_affiliation"])

    def get_formsets_with_inlines(self, request, obj=None):
        formsets_with_inlines = super().get_formsets_with_inlines(request, obj)
        if obj:
            # Если объект уже существует, фильтруем inline-формы по типу
            filtered_formsets = []
            for formset, inline in formsets_with_inlines:
                if (
                    (
                        isinstance(inline, AuthorWithoutRoleInline)
                        and obj.publication_type in ("collection", "article")
                    )
                    or (
                        isinstance(inline, AuthorInline)
                        and obj.publication_type == "monograph"
                    )
                    or (
                        isinstance(inline, AuthorFieldInline)
                        and obj.publication_type == "field_research_report"
                    )
                ):
                    filtered_formsets.append((formset, inline))
                if (
                    (
                        isinstance(inline, ArticleInline)
                        and obj.publication_type == "article"
                    )
                    or (
                        isinstance(inline, MonographInline)
                        and obj.publication_type == "monograph"
                    )
                    or (
                        isinstance(inline, FieldResearchReportInline)
                        and obj.publication_type == "field_research_report"
                    )
                    or (
                        isinstance(inline, CollectionInline)
                        and obj.publication_type == "collection"
                    )
                ):
                    filtered_formsets.append((formset, inline))
            return filtered_formsets
        return formsets_with_inlines

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "js/publication_admin.js",
        )

    fields = (
        "publication_type",
        "grant",
        # "total_affiliation",
        "year_publication",
        "quarter_publication",
        "foreign_work",
        # "count_foreign_work",
    )
    readonly_fields = (
        "total_affiliation",
        #    "count_foreign_work"
    )
