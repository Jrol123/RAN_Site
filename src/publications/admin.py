from django.contrib import admin
from .models import (
    Publication,
    Article,
    Monograph,
    FieldResearchReport,
    Collection,
)  # ... и другие типы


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


# ... инлайны для других типов ...


@admin.register(Publication)
class PublicationAdmin(admin.ModelAdmin):

    list_display = ("id", "publication_type", "get_authors")

    inlines = [ArticleInline, MonographInline]

    def get_authors(self, obj):
        # Вспомогательный метод для отображения в списке
        return obj.authors

    def get_formsets_with_inlines(self, request, obj=None):
        formsets_with_inlines = super().get_formsets_with_inlines(request, obj)
        if obj:
            # Если объект уже существует, фильтруем inline-формы по типу
            filtered_formsets = []
            for formset, inline in formsets_with_inlines:
                if (isinstance(inline, ArticleInline) and obj.publication_type == "article") or (
                    isinstance(inline, MonographInline) and obj.publication_type == "monograph"
                ):
                    print(obj.publication_type)
                    filtered_formsets.append((formset, inline))
            return filtered_formsets
        return formsets_with_inlines

    # get_authors.short_description = "Авторы"

    # def get_form(self, request, obj=None, **kwargs):
    #     print("form")
    #     form = super().get_form(request, obj, **kwargs)
    #     if not (obj or hasattr(obj, "publication_type")):
    #         return form

    #     pt = obj.publication_type
    #     print(pt)
    #     match pt:
    #         case "article":
    #             self.inlines = [ArticleInline]
    #         case "monograph":
    #             self.inlines = [MonographInline]

    #     return form

    # def formfield_for_choice_field(self, db_field, request, **kwargs):
    #     return super().formfield_for_choice_field(db_field, request, **kwargs)

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "js/publication_admin.js",
        )

    # src/ran_site/static/admin/js/publication_admin.js
    # def get_inlines(self, request, obj):
    #     if not hasattr(obj, "publication_type"):
    #         return []
    #     if obj.publication_type == "article":
    #         return [ArticleInline]
    #     elif obj.publication_type == "monograph":
    #         return [MonographInline]
    #         # ... другие условия ...
    #     # Если объект создается (obj is None), inline не показываем,
    #     # чтобы не сбивать пользователя. Он сначала выберет тип.
    #     return []

    # Опционально: можно изменить порядок полей, чтобы publication_type был сверху
    fields = ("publication_type", "authors", "grant", "total_affiliation", "year_publication", "quarter_publication")
