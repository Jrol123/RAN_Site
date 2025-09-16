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
    extra = 0  # Не показывать лишние пустые формы
    can_delete = False
    # Поля, которые будут отображаться в inline-форме
    fields = ("journal_name", "issue_number", "pages", "doi", "type_journal")


class MonographInline(admin.StackedInline):
    model = Monograph
    extra = 0
    can_delete = False
    fields = ("isbn", "printing", "publisher", "chapter", "has_stamp")


# ... инлайны для других типов ...


@admin.register(Publication)
class PublicationAdmin(admin.ModelAdmin):
    list_display = ("id", "publication_type", "get_authors")
    # По умолчанию инлайны скрыты
    inlines = []

    def get_authors(self, obj):
        # Вспомогательный метод для отображения в списке
        return obj.authors

    get_authors.short_description = "Авторы"

    def get_form(self, request, obj=None, **kwargs):
        # Хук для получения формы
        form = super().get_form(request, obj, **kwargs)
        return form

    def get_inlines(self, request, obj):
        # **Ключевой метод:** Динамически возвращаем нужный inline
        if obj:  # Если объект уже существует (редактирование)
            if obj.publication_type == "article":
                return [ArticleInline]
            elif obj.publication_type == "monograph":
                return [MonographInline]
            # ... другие условия ...
        # Если объект создается (obj is None), inline не показываем,
        # чтобы не сбивать пользователя. Он сначала выберет тип.
        return []

    # Опционально: можно изменить порядок полей, чтобы publication_type был сверху
    fields = ("publication_type", "authors", "grant", "total_affiliation")
