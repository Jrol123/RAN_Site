from django.contrib import admin
from django.contrib.contenttypes.admin import (
    BaseGenericInlineFormSet,
    GenericTabularInline,
)

from .models import Author, Department


class AuthorInlineFormset(BaseGenericInlineFormSet):
    def save_new(self, form, commit=True):
        instance = super().save_new(form, commit=False)
        
        print(instance.employee.department)

        instance.department_at_moment = (
            instance.employee.department
        )  # Или другой логика

        if commit:
            instance.save()
            if form.cleaned_data.get("save_m2m", True):
                form.save_m2m()
        return instance


class AuthorInline(GenericTabularInline):
    model = Author
    extra = 1

    formset = AuthorInlineFormset

    fields = (
        "employee",
        #   "department_at_moment", # Сохранять автоматически
        "int_affiliation",
        "role",
    )


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    search_fields = ["name"]  # Поля, по которым будет выполняться поиск
    list_display = ["name"]  # Отображаемые поля в списке


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    autocomplete_fields = ["department_at_moment"]  # Включение автодополнения
