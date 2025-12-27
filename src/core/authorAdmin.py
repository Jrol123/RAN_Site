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
    #34
    class Meta:
        model = Author
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


class AuthorInlineFormset(BaseGenericInlineFormSet):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def save_new(self, form, commit=True):
        instance = super().save_new(form, commit=False)

        instance.department_at_moment = instance.employee.department

        if commit:
            instance.save()
            if form.cleaned_data.get("save_m2m", True):
                form.save_m2m()
        return instance


class AuthorInline(GenericTabularInline):
    model = Author
    extra = 1

    formset = AuthorInlineFormset

    fields = ("employee", "int_affiliation", "role")
    autocomplete_fields = ["employee"]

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

    classes = (
        "author-inline",
        "author_only-inline",
    )
