from django.contrib import admin
from django.contrib.contenttypes.admin import (
    BaseGenericInlineFormSet,
    GenericTabularInline,
)
from django.forms import ModelForm

from .models import Author, Department


class AuthorForm(ModelForm):
    class Meta:
        model = Author
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)

        super().__init__(*args, **kwargs)

        if self.request and not self.instance.pk:
            self.fields["employee"].initial = self.request.user


class AuthorFieldForm(ModelForm):
    class Meta:
        model = Author
        fields = ("employee",)

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)

        super().__init__(*args, **kwargs)
        self.fields["employee"].label = "составитель"

        if self.request and not self.instance.pk:
            self.fields["employee"].initial = self.request.user


class AuthorInlineFieldFormset(BaseGenericInlineFormSet):
    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)
        super().__init__(*args, **kwargs)
        self.form = AuthorFieldForm

    def _construct_form(self, i, **kwargs):
        kwargs["request"] = self.request
        return super()._construct_form(i, **kwargs)

    def save_new(self, form, commit=True):
        instance = super().save_new(form, commit=False)

        instance.department_at_moment = instance.employee.department

        if commit:
            instance.save()
            if form.cleaned_data.get("save_m2m", True):
                form.save_m2m()
        return instance

    classes = ("author_field-inline",)


class AuthorInlineFormset(BaseGenericInlineFormSet):
    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)
        super().__init__(*args, **kwargs)
        self.form = AuthorForm

    def _construct_form(self, i, **kwargs):
        kwargs["request"] = self.request
        return super()._construct_form(i, **kwargs)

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

    classes = (
        "author-inline",
        "basic_author-inline",
    )

    def get_formset(self, request, obj=None, **kwargs):
        FormSet = super().get_formset(request, obj, **kwargs)

        class RequestFormSet(FormSet):
            def __init__(self, *args, **kwargs):
                kwargs["request"] = request
                super().__init__(*args, **kwargs)

        return RequestFormSet


class AuthorWithoutRoleInline(GenericTabularInline):
    model = Author
    extra = 1

    formset = AuthorInlineFormset

    fields = (
        "employee",
        "int_affiliation",
    )

    classes = (
        "author-inline",
        "author_no_role-inline",
    )

    def get_formset(self, request, obj=None, **kwargs):
        FormSet = super().get_formset(request, obj, **kwargs)

        class RequestFormSet(FormSet):
            def __init__(self, *args, **kwargs):
                kwargs["request"] = request
                super().__init__(*args, **kwargs)

        return RequestFormSet


class AuthorFieldInline(GenericTabularInline):
    model = Author
    extra = 1

    formset = AuthorInlineFieldFormset

    fields = ("employee",)

    classes = (
        "author-inline",
        "author_field-inline",
    )

    def get_formset(self, request, obj=None, **kwargs):
        FormSet = super().get_formset(request, obj, **kwargs)

        class RequestFormSet(FormSet):
            def __init__(self, *args, **kwargs):
                kwargs["request"] = request
                super().__init__(*args, **kwargs)

        return RequestFormSet


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    search_fields = ["name"]  # Поля, по которым будет выполняться поиск
    list_display = ["name"]  # Отображаемые поля в списке


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    autocomplete_fields = ["department_at_moment"]  # Включение автодополнения
