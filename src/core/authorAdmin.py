from typing import Any

from django import forms
from django.contrib.contenttypes.admin import (
    BaseGenericInlineFormSet,
    GenericTabularInline,
)
from django.db.models.fields.related import ForeignKey
from django.forms import ModelForm
from django.forms.models import ModelChoiceField
from django.http.request import HttpRequest

from .models import Author


class AuthorForm(ModelForm):
    # 34
    class Meta:
        model = Author
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)
        self.full_mode: bool = kwargs.pop("is_full_mode", False)
        """Может ли текущий пользователь полностью редактировать запись"""
        super().__init__(*args, **kwargs)

        if self._is_being_created:
            return

        if self.full_mode:
            return
        else:
            # Только пользователь с полным доступом может добавлять и убирать авторов
            self.fields["employee"].disabled = True
            self.fields["employee"].widget.attrs["readonly"] = True

        if not self._is_being_created and not self.can_edit:
            # Пользователь не имеед доступа к данной форме
            for field in self.fields:
                self.fields[field].disabled = True
                self.fields[field].widget.attrs["readonly"] = True

    @property
    def _is_being_created(self):
        """Впервые ли открыта форма (a. k. a. есть ли данные)"""
        return not (self.request and self.instance.pk)

    @property
    def can_edit(self):
        """Может ли текущий пользователь редактировать эту форму"""
        return self.full_mode or self.instance.employee == self.request.user

    # def clean(self):
    #     """Дополнительная валидация."""
    #     cleaned_data = super().clean()

    #     # Проверяем, что пользователь не пытается изменить чужую запись
    #     if self.instance and self.instance.pk and self.request:
    #         if not self.can_edit():
    #             raise ValidationError(
    #                 "Вы не можете редактировать записи других авторов."
    #             )

    #     return cleaned_data


class AuthorInlineFormset(BaseGenericInlineFormSet):
    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)
        self.parent_instance = kwargs.get("instance", None)

        if self.parent_instance and self.parent_instance.pk:
            self.extra = 0
            self.initial_authors = []
            self.can_delete = self.has_full_access
        else:
            self.extra = 1
            self.initial_authors = [
                {
                    "employee": self.request.user,
                    # "content_object": self.parent_instance,
                }
            ]

        super().__init__(*args, initial=self.initial_authors, **kwargs)

    @property
    def has_full_access(self):
        """Пользователь может редактировать запись полностью"""
        return self.has_rights or self.is_creator

    @property
    def is_creator(self):
        """Является ли текущий пользователь автором записи"""
        return self.request.user == self.parent_instance.created_by  # type: ignore

    @property
    def has_rights(self):
        """Имеются ли права у текущего пользователя на полное редактирование записи (является суперпользователем или же находится в нужной группе)"""
        return self.request.user.is_superuser

    def add_fields(self, form, index):
        super().add_fields(form, index)
        #! TODO: Удалять ТОЛЬКО если текущий пользователь не может это сделать
        if not self.has_full_access:
            if "DELETE" in form.fields:
                print(form.fields["DELETE"])
                del form.fields["DELETE"]
            if "ADD" in form.fields:
                del form.fields["ADD"]

    def _construct_form(self, i, **kwargs):
        """Передаем request в каждую форму."""
        kwargs["request"] = self.request
        kwargs["is_full_mode"] = self.has_full_access
        return super()._construct_form(i, **kwargs)

    @property
    def _new_init(self):
        """Инициализируется ли formset в первый раз"""
        return self.extra == 1

    # TODO: Убрать костыли. Объект не попадает в result. Вероятно, из-за отсутствующих полей. https://docs.djangoproject.com/en/5.2/topics/forms/formsets/#using-initial-data-with-a-formset
    def save(self, commit=True):
        result = super().save(commit=False)
        # print(self._new_init, len(self.forms), len(result))
        # Если длина не совпадает - пропущен initial_author
        if self._new_init and len(self.forms) != len(result):
            # Может случиться случай с несколькими initial_author, когда каждый из них присутствует в форме, но у некоторых из них несколько ролей. И как уже такое отлавливать...
            # `int_affilitation` и `role` записываются в `save_related` в `self.initial_authors[0]` (см. publications/admin.py для примера)

            # Список моделей, кому это может понадобиться: научные руководства, организационные работы, преподавательская деятельность, публикации, экспертизы
            for initial_author, initial_form in zip(
                self.initial_authors[::-1],
                self.forms[: len(self.initial_authors)][::-1],
            ):
                if not any(
                    instance.employee == initial_author["employee"]
                    for instance in result
                ):
                    result.insert(
                        0,
                        self.model(
                            content_object=self.instance,
                            employee=initial_author["employee"],
                            int_affiliation=initial_author.get("int_affiliation", 1),
                            role=initial_author.get("role"),
                        ),
                    )

        for author in result:
            author.department_at_moment = author.employee.department
            if author.employee == self.request.user:
                author.has_read = True
            if commit:
                author.save()
        return result


class AuthorInline(GenericTabularInline):
    model = Author
    extra = 1

    formset = AuthorInlineFormset  # type:ignore
    form = AuthorForm

    fields = ("employee", "int_affiliation", "role")
    autocomplete_fields = ["employee"]

    def get_formset(self, request, obj=None, **kwargs):
        FormSet = super().get_formset(request, obj, **kwargs)

        class RequestFormSet(FormSet):
            def __init__(self, *args, **kwargs):
                kwargs["request"] = request
                super().__init__(*args, **kwargs)

        return RequestFormSet

    classes = (
        "author-inline",
        "basic_author-inline",
    )


class AuthorWithoutAffiliationInline(GenericTabularInline):
    model = Author
    extra = 1

    formset = AuthorInlineFormset  # type:ignore
    form = AuthorForm

    fields = ("employee", "role")
    autocomplete_fields = ["employee"]

    def get_formset(self, request, obj=None, **kwargs):
        FormSet = super().get_formset(request, obj, **kwargs)

        class RequestFormSet(FormSet):
            def __init__(self, *args, **kwargs):
                kwargs["request"] = request
                super().__init__(*args, **kwargs)

        return RequestFormSet

    classes = (
        "author-inline",
        "author_no_affiliation-inline",
    )


class AuthorWithoutRoleInline(GenericTabularInline):
    model = Author
    extra = 1

    formset = AuthorInlineFormset  # type:ignore
    form = AuthorForm

    fields = (
        "employee",
        "int_affiliation",
    )
    autocomplete_fields = ["employee"]

    def get_formset(self, request, obj=None, **kwargs):
        FormSet = super().get_formset(request, obj, **kwargs)

        class RequestFormSet(FormSet):
            def __init__(self, *args, **kwargs):
                kwargs["request"] = request
                super().__init__(*args, **kwargs)

        return RequestFormSet

    classes = (
        "author-inline",
        "author_no_role-inline",
    )


class AuthorOnlyInline(GenericTabularInline):
    model = Author
    extra = 1

    formset = AuthorInlineFormset  # type:ignore
    form = AuthorForm

    fields = ("employee",)
    autocomplete_fields = ["employee"]

    def formfield_for_foreignkey(
        self, db_field: ForeignKey, request: HttpRequest, **kwargs: Any
    ) -> ModelChoiceField | None:
        if db_field.name == "employee":
            # Меняем label
            kwargs["label"] = "составитель"
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def get_formset(self, request, obj=None, **kwargs):
        FormSet = super().get_formset(request, obj, **kwargs)

        class RequestFormSet(FormSet):
            def __init__(self, *args, **kwargs):
                kwargs["request"] = request
                super().__init__(*args, **kwargs)

        return RequestFormSet

    classes = (
        "author-inline",
        "author_only-inline",
    )
