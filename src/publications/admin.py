from django.contrib import admin

from core.admin import AuthorWithoutRoleInline
from core.models import Author

from .models import Article, Collection, FieldResearchReport, Monograph, Publication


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

    list_display = (
        "id",
        "publication_type",
        "display_authors",  # Добавьте "display_authors" в list_display
    )

    inlines = [
        AuthorWithoutRoleInline,
        ArticleInline,
        MonographInline,
        FieldResearchReportInline,
        CollectionInline,
    ]
    
    # def save_model(self, request, obj, form, change):
        
    #     if obj.foreign_work:
            
    #     return super().save_model(request, obj, form, change)

    # def save(self, *args, **kwargs):
    #     if self.foreign_work:
    #         self.count_foreign_work = len(self.foreign_work)
    #     else:
    #         self.count_foreign_work = 0
    #     super().save(*args, **kwargs)

    # Добавьте этот метод в класс
    # def display_authors(self, obj):
    #     """
    #     Возвращает строку со всеми авторами, привязанными к этой публикации.
    #     """
    #     # Фильтруем авторов по связанному объекту (publication) через GenericForeignKey
    #     authors = Author.objects.filter(content_type__model='publication', object_id=obj.id)

    #     # Форматируем имена авторов в строку
    #     author_names = [str(author.employee) for author in authors] # Используйте нужные поля из модели Author/Employee
    #     return ", ".join(author_names) if author_names else "Нет авторов"

    def display_authors(self, obj):
        """
        Возвращает строку со всеми авторами, привязанными к этой публикации.
        """
        # Добавьте отладочный вывод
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

    def get_formsets_with_inlines(self, request, obj=None):
        formsets_with_inlines = super().get_formsets_with_inlines(request, obj)
        if obj:
            # Если объект уже существует, фильтруем inline-формы по типу
            filtered_formsets = []
            for formset, inline in formsets_with_inlines:
                if isinstance(inline, AuthorWithoutRoleInline):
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
                        and obj.publication_type == "collection-inline"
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
        "int_total_affiliation",
        "year_publication",
        "quarter_publication",
        "foreign_work",
    )
