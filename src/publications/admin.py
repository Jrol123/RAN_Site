from django.contrib import admin
from nested_admin import (NestedModelAdmin, NestedStackedInline,
                          NestedTabularInline)

from core.admin import AuthorInline, ObjectAuthorsInline
from core.models import ObjectAuthors

from .models import (Article, Collection, FieldResearchReport, Monograph,
                     Publication)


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


class FieldResearchReportInline(admin.StackedInline):
    model = FieldResearchReport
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

    list_display = ("id", "publication_type", "get_authors")
    
    # form = ObjectAuthorsForm

    inlines = [
        ObjectAuthorsInline,
        ArticleInline,
        MonographInline,
        FieldResearchReportInline,
        CollectionInline,
    ]
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj_authors = ObjectAuthors.objects.create()
            obj.authors = obj_authors
        return super().save_model(request, obj, form, change)

    def get_authors(self, obj):
        # Вспомогательный метод для отображения в списке
        return obj.authors

    def get_formsets_with_inlines(self, request, obj=None):
        formsets_with_inlines = super().get_formsets_with_inlines(request, obj)
        if obj:
            # Если объект уже существует, фильтруем inline-формы по типу
            filtered_formsets = []
            for formset, inline in formsets_with_inlines:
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
                        and obj.publication_type == "collection-inline"
                    )
                ):
                    print(obj.publication_type)
                    filtered_formsets.append((formset, inline))
            return filtered_formsets
        return formsets_with_inlines

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "js/publication_admin.js",
        )

    # Опционально: можно изменить порядок полей, чтобы publication_type был сверху
    fields = (
        "publication_type",
        "grant",
        "total_affiliation",
        "year_publication",
        "quarter_publication",
    )
