from dal import autocomplete
from django import forms
from django.contrib import admin
from django.urls.resolvers import URLPattern

from core.abstraction.abstractAdmin import AbstractAdmin
from core.abstraction.abstractForms import DatesFormMixin
from core.abstraction.abstractInlines import DatesInlineMixin, RLSInlineMixin
from core.authorAdmin import (
    AuthorInlineFormset,
    AuthorOnlyInline,
    AuthorInline,
    AuthorWithoutRoleInline,
)
from core.models import Author
from core.views import journal_details

from .models import Article, Collection, FieldResearchReport, Monograph, Publication


# region Inlines
class ArticleForm(forms.ModelForm):
    # journal_type = forms.CharField(
    #     # label='Тип журнала',
    #     required=True,
    #     disabled=True,
    #     widget=forms.TextInput(attrs={'readonly': 'readonly'})
    # )
    # journal_type_level = forms.CharField(
    #     # label='Квартиль',
    #     required=True,
    #     disabled=True,
    #     widget=forms.TextInput(attrs={'readonly': 'readonly'})
    # )
    class Meta:
        fields = "__all__"
        widgets = {
            "journal_type": forms.TextInput(
                attrs={
                    "readonly": "readonly",
                    "id": "id_journal_type",
                }
            ),
            "journal_type_level": forms.TextInput(
                attrs={
                    "readonly": "readonly",
                    "id": "id_journal_type_level",
                }
            ),
            # "journal_type_level": forms.MultipleHiddenInput(
            #     attrs={
            #         "readonly": "readonly",
            #     }
            # ),
            # "journal": autocomplete.Select2(
            #     url="journal-autocomplete",
            #     attrs={
            #         "data-minimum-input-length": 2,
            #         "tags": True,
            #     },
            # ),
            "journal": autocomplete.ModelSelect2(
                url="journal-autocomplete",  # Имя URL из urls.py
                # forward=["journal_type"],  # Имя поля, значение которого нужно передать
                attrs={
                    "data-allow-clear": "false",
                    # "id": "id_journal"
                },
            ),
        }

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "js/publication_article_admin.js",
        )


class ArticleInline(RLSInlineMixin, admin.StackedInline):
    model = Article
    form = ArticleForm
    min_num = 1  # Не показывать лишние пустые формы
    can_delete = False
    # Поля, которые будут отображаться в inline-форме
    fields = (
        "journal",
        "journal_type",
        "journal_type_level",
        "issue_number",
        "pages",
        "doi",
    )
    # readonly_fields = ["journal_type", "journal_type_level"]
    autocomplete_fields = ["journal"]

    classes = ("article-inline",)


class MonographInline(RLSInlineMixin, admin.StackedInline):
    model = Monograph
    min_num = 1
    can_delete = False
    fields = ("isbn", "printing", "publisher", "chapter", "has_stamp")

    classes = ("monograph-inline",)


class FieldResearchReportForm(DatesFormMixin, forms.ModelForm):

    class Meta:
        model = FieldResearchReport
        exclude = DatesFormMixin.Meta.exclude
        widgets = DatesFormMixin.Meta.widgets


class FieldResearchReportInline(RLSInlineMixin, DatesInlineMixin, admin.StackedInline):
    model = FieldResearchReport
    form = FieldResearchReportForm
    min_num = 1
    can_delete = False

    fields = ["dates", "place", "place_with_report"]

    classes = ("field_research_report-inline",)


class CollectionInline(RLSInlineMixin, admin.StackedInline):
    model = Collection
    min_num = 1
    can_delete = False

    classes = ("collection-inline",)


# endregion


@admin.register(Publication)
class PublicationAdmin(AbstractAdmin):

    list_display = ("id", "publication_type", "display_authors", "total_affiliation")

    autocomplete_fields = ["grant"]

    inlines = [
        AuthorWithoutRoleInline,
        AuthorOnlyInline,
        AuthorInline,
        ArticleInline,
        MonographInline,
        FieldResearchReportInline,
        CollectionInline,
    ]

    # def get_urls(self) -> list[URLPattern]:
    #     from django.urls import path

    #     urls = super().get_urls()
    #     custom_urls = [
    #         path(
    #             "journal-details/",
    #             self.admin_site.admin_view(journal_details),
    #             name="publicationarticle-journal-details",
    #         ),
    #     ]
    #     return custom_urls + urls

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
                None,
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
        return ",\n".join(author_names) if author_names else "Нет авторов"

    # Добавьте короткое описание для заголовка столбца в админке
    display_authors.short_description = "Авторы"  # type:ignore

    def save_formset(self, request, form, formset, change):
        # change = False при начальном создании
        if isinstance(formset, AuthorInlineFormset) and not change:
            # Поскольку initial_authors состоит только из одного автора (текущего пользователя) я просто беру из формы значение и всё
            check_val = request.POST.get("publication_type")
            if check_val in ("collection", "article"):
                id_pub = "0"
            elif check_val in ("monograph",):
                id_pub = "3-0"
            elif check_val in ("field_research_report",):
                id_pub = "2-0"
            formset.initial_authors[0]["int_affiliation"] = request.POST.get(
                f"core-author-content_type-object_id-{id_pub}-int_affiliation", 1
            )
            formset.initial_authors[0]["role"] = request.POST.get(
                f"core-author-content_type-object_id-{id_pub}-role"
            )

        formset.save()

    def save_related(self, request, form, formsets, change):
        """
        Вызывается после сохранения всех инлайнов (авторов).
        """
        form.save_m2m()
        for formset in formsets:
            self.save_formset(request, form, formset, change=change)

        form.instance.total_affiliation = form.instance.calculate_total_affiliation()
        form.instance.save(update_fields=["total_affiliation"])

    def get_formsets_with_inlines(self, request, obj=None):
        formsets_with_inlines = super().get_formsets_with_inlines(request, obj)
        if obj:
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
                        isinstance(inline, AuthorOnlyInline)
                        and obj.publication_type == "field_research_report"
                    )
                ):
                    filtered_formsets.append((formset, inline))
                elif (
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
            # print("I have following FF: ", filtered_formsets)
            return filtered_formsets

        if request.method == "POST":
            publication_type = request.POST.get("publication_type")
            filtered_formsets = []
            for formset, inline in formsets_with_inlines:
                if (
                    (
                        isinstance(inline, AuthorWithoutRoleInline)
                        and publication_type in ("collection", "article")
                    )
                    or (
                        isinstance(inline, AuthorInline)
                        and publication_type == "monograph"
                    )
                    or (
                        isinstance(inline, AuthorOnlyInline)
                        and publication_type == "field_research_report"
                    )
                ):
                    filtered_formsets.append((formset, inline))
                elif (
                    (
                        isinstance(inline, ArticleInline)
                        and publication_type == "article"
                    )
                    or (
                        isinstance(inline, MonographInline)
                        and publication_type == "monograph"
                    )
                    or (
                        isinstance(inline, FieldResearchReportInline)
                        and publication_type == "field_research_report"
                    )
                    or (
                        isinstance(inline, CollectionInline)
                        and publication_type == "collection"
                    )
                ):
                    filtered_formsets.append((formset, inline))
            return filtered_formsets

        return formsets_with_inlines

    def render_change_form(self, request, context, *args, **kwargs):
        """Добавляем тип публикации в контекст даже в режиме readonly."""
        obj = kwargs.get("obj")

        # Добавляем тип публикации в контекст
        if obj:
            context["is_already_created"] = True
            context["publication_type_value"] = obj.publication_type
        else:
            context["is_already_created"] = False

        return super().render_change_form(request, context, *args, **kwargs)

    change_form_template = "admin/publications/publication/change_form.html"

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
