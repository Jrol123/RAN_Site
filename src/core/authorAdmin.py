from typing import Any

from django import forms
from django.contrib.contenttypes.admin import (
    BaseGenericInlineFormSet,  # type: ignore
    GenericTabularInline,
)
from django.db.models.fields.related import ForeignKey
from django.forms import ModelForm
from django.forms.models import ModelChoiceField
from django.http.request import HttpRequest
from django.db.models import Q
from django.contrib.contenttypes.models import ContentType

from core.managers import RLSManagerPermissions

from .models import Author


# TODO: #44 Сделать подобный `__init__` для abstractForm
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

        if self._is_being_created or self.full_mode:
            return
        else:
            # Только пользователь с полным доступом может добавлять и убирать авторов
            self.fields["employee"].disabled = True
            self.fields["employee"].widget.attrs["readonly"] = True

        if not self._is_being_created and not self.can_edit_form:
            # Пользователь не имеед доступа к данной форме
            for field in self.fields:
                self.fields[field].disabled = True
                self.fields[field].widget.attrs["readonly"] = True

    def can_edit(self) -> bool:
        return True

    @property
    def _is_being_created(self) -> bool:
        """Впервые ли открыта форма (a. k. a. есть ли данные)"""
        return not (self.request and self.instance.pk)

    @property
    def can_edit_form(self):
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
        self.has_full_access = RLSManagerPermissions.can_edit_object(self.request.user, self.parent_instance)  # type: ignore
        """Пользователь может редактировать запись полностью"""

        if self.parent_instance and self.parent_instance.pk:
            self.extra = 0
            self.initial_authors = []
        else:
            self.extra = 1
            self.initial_authors = [
                {
                    "employee": self.request.user,
                    # "content_object": self.parent_instance,
                }
            ]

        # print(self.forms)

        super().__init__(*args, initial=self.initial_authors, **kwargs)

        if self.parent_instance and self.parent_instance.pk:
            found_author_objs = kwargs["queryset"].filter(
                Q(employee=self.request.user)
                & Q(
                    content_type=ContentType.objects.get_for_model(self.parent_instance)
                )
                & Q(object_id=self.parent_instance.id)
            )
            for author in found_author_objs:
                if author.employee == self.request.user:
                    author.has_read = True
                    author.save()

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
        if not self._new_init:
            for form in self.forms:
                form: AuthorForm
                if 'DELETE' in form.changed_data:
                    # self.model.objects.get(id=form.fields["id"])
                    form.cleaned_data["id"].delete()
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
            if self._new_init or not author.pk:
                author.department_at_moment = (
                    author.employee.department
                )  # Мне кажется, не стоит каждый раз переделывать департамент, поэтому он устанавливается только в случае инициализации
            if author.employee == self.request.user:
                author.has_read = True
            if commit:
                author.save()
        return result


class AuthorMixin(GenericTabularInline):
    model = Author
    extra = 1

    formset = AuthorInlineFormset  # type:ignore
    form = AuthorForm

    fields = ("employee",)
    autocomplete_fields = ["employee"]

    classes = ("author-inline",)

    def _has_full_access(self, request, obj) -> bool:
        """Пользователь может редактировать запись полностью"""
        return RLSManagerPermissions.can_edit_object(request.user, obj)

    def has_change_permission(
        self, request: HttpRequest, obj: Any | None = ...
    ) -> bool:
        return True

    def has_add_permission(self, request, obj=None) -> bool:
        return self._has_full_access(request, obj)

    def has_delete_permission(self, request, obj=None) -> bool:
        return self._has_full_access(request, obj)

    def get_formset(self, request, obj=None, **kwargs):
        FormSet = super().get_formset(request, obj, **kwargs)

        class RequestFormSet(FormSet):
            def __init__(self, *args, **kwargs):
                kwargs["request"] = request
                super().__init__(*args, **kwargs)

        return RequestFormSet


class AuthorInline(AuthorMixin, GenericTabularInline):
    fields = AuthorMixin.fields + (
        "int_affiliation",
        "role",
    )  # type: ignore

    classes = AuthorMixin.classes + ("basic_author-inline",)  # type: ignore


class AuthorWithoutAffiliationInline(AuthorMixin, GenericTabularInline):
    fields = AuthorMixin.fields + ("role",)  # type: ignore

    classes = AuthorMixin.classes + ("author_no_affiliation-inline",)  # type: ignore


class AuthorWithoutRoleInline(AuthorMixin, GenericTabularInline):
    fields = AuthorMixin.fields + ("int_affiliation",)  # type: ignore

    classes = AuthorMixin.classes + ("author_no_role-inline",)  # type: ignore


class AuthorOnlyInline(AuthorMixin, GenericTabularInline):
    fields = AuthorMixin.fields

    classes = AuthorMixin.classes + ("author_only-inline",)  # type: ignore

    def formfield_for_foreignkey(
        self, db_field: ForeignKey, request: HttpRequest, **kwargs: Any
    ) -> ModelChoiceField | None:
        if db_field.name == "employee":
            # Меняем label
            kwargs["label"] = "составитель"
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
