from typing import Any

from django.contrib.contenttypes.admin import (BaseGenericInlineFormSet,
                                               GenericTabularInline)
from django.db.models.fields.related import ForeignKey
from django.forms.models import ModelChoiceField
from django.http.request import HttpRequest

from .models import Author

# class AuthorForm(ModelForm):
#     class Meta:
#         model = Author
#         fields = "__all__"

#     # Переопределяем поле, чтобы изменить его label
#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)


# class AuthorFieldForm(ModelForm):
#     class Meta:
#         model = Author
#         fields = ("employee",)
#         autocomplete_fields = ["employee"]

#     # Переопределяем поле, чтобы изменить его label
#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)

#         admin_site = admin.site
#         employee_field = Author._meta.get_field('employee')
#         self.fields['employee'].widget = AutocompleteSelect(
#             employee_field.remote_field,
#             admin_site,
#             # attrs={'data-theme': 'admin-autocomplete'}
#         )
#         self.fields["employee"].label = "составитель"


class AuthorInlineOnlyFormset(BaseGenericInlineFormSet):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # self.fields["employee"].label = "составитель"
        # self.form = AuthorFieldForm

    def save_new(self, form, commit=True):
        instance = super().save_new(form, commit=False)

        instance.department_at_moment = instance.employee.department

        if commit:
            instance.save()
            if form.cleaned_data.get("save_m2m", True):
                form.save_m2m()
        return instance

    # classes = ("author_field-inline",)


class AuthorInlineFormset(BaseGenericInlineFormSet):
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

    formset = AuthorInlineOnlyFormset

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
