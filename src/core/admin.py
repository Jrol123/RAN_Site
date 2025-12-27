from django.contrib import admin
from django.contrib.admin.widgets import AdminDateWidget
from django.contrib.contenttypes.admin import (BaseGenericInlineFormSet,
                                               GenericTabularInline)
from django.contrib.postgres.forms import RangeWidget
from django.forms import ModelForm

from .models import Author, Department, Grant


class GrantForm(ModelForm):
    class Meta:
        model = Grant
        fields = "__all__"
        widgets = {
            "grant_term": RangeWidget(AdminDateWidget()),
        }


class AuthorForm(ModelForm):
    class Meta:
        model = Author
        fields = "__all__"

    # Переопределяем поле, чтобы изменить его label
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


class AuthorFieldForm(ModelForm):
    class Meta:
        model = Author
        fields = ("employee",)

    # Переопределяем поле, чтобы изменить его label
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["employee"].label = "составитель"


class AuthorInlineOnlyFormset(BaseGenericInlineFormSet):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.form = AuthorFieldForm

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
    
class AuthorWithoutAffiliationInline(GenericTabularInline):
    model = Author
    extra = 1

    formset = AuthorInlineFormset

    fields = ("employee", "role")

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

    classes = (
        "author-inline",
        "author_no_role-inline",
    )


class AuthorOnlyInline(GenericTabularInline):
    model = Author
    extra = 1

    formset = AuthorInlineOnlyFormset

    fields = ("employee",)

    classes = (
        "author-inline",
        "author_only-inline",
    )


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    search_fields = ["name"]  # Поля, по которым будет выполняться поиск
    list_display = ["name"]  # Отображаемые поля в списке


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    autocomplete_fields = ["department_at_moment"]  # Включение автодополнения
    
    
@admin.register(Grant)
class GrantAdmin(admin.ModelAdmin):
    form = GrantForm
