from typing import Any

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
        super().__init__(*args, **kwargs)


class AuthorInlineFormset(BaseGenericInlineFormSet):
    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)
        self.parent_instance = kwargs.get("instance", None)

        if self.parent_instance and self.parent_instance.pk:
            self.extra = 0
        else:
            self.extra = 1

        initial = [
            {
                "employee": self.request.user,
                # "content_object": self.parent_instance,
            }
        ]

        super().__init__(*args, initial=initial, **kwargs)

    @property
    def _new_init(self):
        """Инициализируется ли formset в первый раз"""
        return self.extra == 1

    # TODO: Убрать костыли. Объект не попадает в result. Вероятно, из-за отсутствующих полей. https://docs.djangoproject.com/en/5.2/topics/forms/formsets/#using-initial-data-with-a-formset
    def save(self, commit=True):
        result = super().save(commit=False)
        if (
            self._new_init
            and not any(instance.employee == self.request.user for instance in result)
            and len(self.forms) != len(result)
        ):
            result.insert(
                0, self.model(content_object=self.instance, employee=self.request.user)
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

    formset = AuthorInlineFormset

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

    formset = AuthorInlineFormset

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

    formset = AuthorInlineFormset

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

    formset = AuthorInlineFormset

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
